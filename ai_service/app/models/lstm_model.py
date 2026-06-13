"""
LSTM Model definition for product recommendation.
Implements Section 3.4 - Sequence Modeling using LSTM.

Predicts the next product a user is likely to interact with
based on their behavioral sequence (view, click, add_to_cart).
"""

import torch
import torch.nn as nn


class ProductLSTM(nn.Module):
    """
    LSTM model for sequential product recommendation.

    Architecture (Section 3.4.2):
        Input → LSTM → Linear → Output

    Args:
        input_dim: Dimension of product embeddings
        hidden_dim: LSTM hidden state dimension
        output_dim: Number of products (classification output)
        num_layers: Number of LSTM layers
        dropout: Dropout rate for regularization
    """

    def __init__(
        self,
        input_dim: int = 10,
        hidden_dim: int = 64,
        output_dim: int = 100,
        num_layers: int = 2,
        dropout: float = 0.2,
    ):
        super().__init__()
        self.hidden_dim = hidden_dim
        self.num_layers = num_layers

        # Product embedding layer
        self.embedding = nn.Embedding(output_dim, input_dim)

        # LSTM layer (Section 3.4.2)
        self.lstm = nn.LSTM(
            input_dim,
            hidden_dim,
            num_layers=num_layers,
            batch_first=True,
            dropout=dropout if num_layers > 1 else 0,
        )

        # Fully connected output layer
        self.fc = nn.Sequential(
            nn.Linear(hidden_dim, hidden_dim // 2),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(hidden_dim // 2, output_dim),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """
        Forward pass.

        Args:
            x: Input tensor of product IDs, shape (batch_size, seq_length)

        Returns:
            Output logits, shape (batch_size, output_dim)
        """
        # Embed product IDs
        embedded = self.embedding(x)  # (batch, seq, input_dim)

        # LSTM forward
        out, _ = self.lstm(embedded)  # (batch, seq, hidden_dim)

        # Take last time step output
        out = out[:, -1, :]  # (batch, hidden_dim)

        # Classification
        return self.fc(out)  # (batch, output_dim)

    def predict_top_k(
        self,
        sequence: torch.Tensor,
        k: int = 10,
        exclude_ids: list = None,
    ) -> list:
        """
        Predict top-k next products given a behavior sequence.

        Args:
            sequence: Tensor of product IDs in the user's history
            k: Number of top predictions to return
            exclude_ids: Product IDs to exclude (already bought/viewed)

        Returns:
            List of (product_id, score) tuples
        """
        self.eval()
        with torch.no_grad():
            logits = self.forward(sequence.unsqueeze(0))
            probabilities = torch.softmax(logits, dim=-1).squeeze(0)

            if exclude_ids:
                for pid in exclude_ids:
                    if 0 <= pid < probabilities.size(0):
                        probabilities[pid] = 0.0

            top_scores, top_indices = torch.topk(probabilities, k)
            return [
                (idx.item(), score.item())
                for idx, score in zip(top_indices, top_scores)
            ]
