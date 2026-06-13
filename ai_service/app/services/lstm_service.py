"""
LSTM Service - Manages LSTM model lifecycle and inference.
Implements Section 3.4: Sequence Modeling for product prediction.
"""

import torch
import numpy as np
import logging
from typing import List, Tuple, Optional
from app.models.lstm_model import ProductLSTM
from app.config import settings
from app.services.vocab_mapper import VocabMapper

logger = logging.getLogger(__name__)


class LSTMService:
    """
    Service layer for LSTM model operations.
    Handles model loading, training, and inference.

    Uses VocabMapper to convert product IDs to contiguous indices,
    avoiding index collisions when product IDs exceed output_dim.
    """

    _model: Optional[ProductLSTM] = None
    _is_initialized: bool = False

    @classmethod
    def initialize(cls):
        """Initialize the LSTM model with vocab-aware output dimension."""
        # Determine output dimension from VocabMapper
        vocab_size = VocabMapper.vocab_size()
        output_dim = max(vocab_size, settings.LSTM_OUTPUT_DIM)

        cls._model = ProductLSTM(
            input_dim=settings.LSTM_INPUT_DIM,
            hidden_dim=settings.LSTM_HIDDEN_DIM,
            output_dim=output_dim,
        )

        # Try to load pre-trained weights
        try:
            state_dict = torch.load(
                settings.LSTM_MODEL_PATH,
                map_location=torch.device("cpu"),
                weights_only=True,
            )
            # Only load if dimensions match
            saved_embed_size = state_dict.get("embedding.weight", torch.empty(0)).shape[0]
            if saved_embed_size == output_dim:
                cls._model.load_state_dict(state_dict)
                logger.info("Loaded pre-trained LSTM model from %s", settings.LSTM_MODEL_PATH)
            else:
                logger.info(
                    "Pre-trained model dimension mismatch (saved=%d, current=%d). "
                    "Using fresh model.",
                    saved_embed_size,
                    output_dim,
                )
        except FileNotFoundError:
            logger.info(
                "No pre-trained model found at %s. "
                "Using randomly initialized model (will train on incoming data).",
                settings.LSTM_MODEL_PATH,
            )
        except Exception as e:
            logger.warning("Error loading LSTM model: %s", str(e))

        cls._model.eval()
        cls._is_initialized = True
        logger.info(
            "LSTM initialized (output_dim=%d, vocab_size=%d)",
            output_dim,
            vocab_size,
        )

    @classmethod
    def predict(
        cls,
        user_sequence: List[int],
        top_k: int = 10,
        exclude_ids: List[int] = None,
    ) -> List[Tuple[int, float]]:
        """
        Predict next products from a user's behavioral sequence.

        Args:
            user_sequence: List of product IDs the user interacted with (in order)
            top_k: Number of top predictions
            exclude_ids: Products to exclude from results

        Returns:
            List of (product_id, confidence_score) tuples
        """
        if not cls._is_initialized or cls._model is None:
            logger.warning("LSTM model not initialized, returning empty predictions.")
            return []

        try:
            # Convert product IDs to contiguous indices via VocabMapper
            seq_length = 10
            index_sequence = [VocabMapper.id_to_index(pid) for pid in user_sequence]

            if len(index_sequence) < seq_length:
                padded = [0] * (seq_length - len(index_sequence)) + index_sequence
            else:
                padded = index_sequence[-seq_length:]

            # Clamp to valid index range (safety net)
            max_idx = cls._model.embedding.num_embeddings - 1
            padded = [min(max(0, idx), max_idx) for idx in padded]

            # Convert exclude_ids to indices
            exclude_indices = []
            if exclude_ids:
                exclude_indices = [
                    VocabMapper.id_to_index(pid)
                    for pid in exclude_ids
                    if VocabMapper.contains(pid)
                ]

            sequence_tensor = torch.tensor([padded], dtype=torch.long)
            index_results = cls._model.predict_top_k(
                sequence_tensor.squeeze(0),
                k=top_k,
                exclude_ids=exclude_indices,
            )

            # Convert indices back to product IDs
            results = []
            for idx, score in index_results:
                product_id = VocabMapper.index_to_id(idx)
                if product_id is not None:
                    results.append((product_id, score))

            return results
        except Exception as e:
            logger.error("LSTM prediction error: %s", str(e))
            return []

    @classmethod
    def train_on_sequences(
        cls,
        sequences: List[List[int]],
        targets: List[int],
        epochs: int = 10,
        lr: float = 0.001,
    ):
        """
        Train the LSTM model on user behavior sequences.
        Uses VocabMapper to translate product IDs.

        Args:
            sequences: List of product ID sequences
            targets: Target product IDs (next product in sequence)
            epochs: Number of training epochs
            lr: Learning rate
        """
        if cls._model is None:
            cls.initialize()

        # Register any new product IDs in the vocab
        all_ids = set()
        for seq in sequences:
            all_ids.update(seq)
        all_ids.update(targets)
        VocabMapper.build_from_product_ids(list(all_ids))

        # Check if model needs resizing
        vocab_size = VocabMapper.vocab_size()
        if vocab_size > cls._model.embedding.num_embeddings:
            logger.info(
                "Vocab grew (%d > %d), reinitializing LSTM model.",
                vocab_size,
                cls._model.embedding.num_embeddings,
            )
            cls._model = ProductLSTM(
                input_dim=settings.LSTM_INPUT_DIM,
                hidden_dim=settings.LSTM_HIDDEN_DIM,
                output_dim=vocab_size,
            )

        cls._model.train()
        criterion = torch.nn.CrossEntropyLoss()
        optimizer = torch.optim.Adam(cls._model.parameters(), lr=lr)

        seq_length = 10
        for epoch in range(epochs):
            total_loss = 0.0
            for seq, target in zip(sequences, targets):
                # Convert to indices via VocabMapper
                index_seq = [VocabMapper.id_to_index(pid) for pid in seq]
                target_idx = VocabMapper.id_to_index(target)

                if len(index_seq) < seq_length:
                    padded = [0] * (seq_length - len(index_seq)) + index_seq
                else:
                    padded = index_seq[-seq_length:]

                x = torch.tensor([padded], dtype=torch.long)
                y = torch.tensor([target_idx], dtype=torch.long)

                optimizer.zero_grad()
                output = cls._model(x)
                loss = criterion(output, y)
                loss.backward()
                optimizer.step()

                total_loss += loss.item()

            avg_loss = total_loss / max(len(sequences), 1)
            logger.info("Epoch %d/%d - Loss: %.4f", epoch + 1, epochs, avg_loss)

        cls._model.eval()

        # Save trained model and vocab
        try:
            torch.save(cls._model.state_dict(), settings.LSTM_MODEL_PATH)
            logger.info("Model saved to %s", settings.LSTM_MODEL_PATH)
        except Exception as e:
            logger.warning("Could not save model: %s", str(e))

        VocabMapper.save()

    @classmethod
    def is_ready(cls) -> bool:
        """Check if the LSTM model is ready for inference."""
        return cls._is_initialized and cls._model is not None
