"""
Vocabulary Mapper - Maps product IDs to contiguous LSTM indices.

Solves the index collision problem where product IDs (potentially large
or sparse integers) must be mapped to a dense [0, N) range for the
nn.Embedding layer in the LSTM model.

Usage:
    mapper = VocabMapper()
    mapper.build_from_product_ids([5, 102, 999])
    idx = mapper.id_to_index(102)   # → 2 (0 is reserved for padding)
    pid = mapper.index_to_id(2)     # → 102
"""

import json
import os
import logging
from typing import List, Optional, Dict

logger = logging.getLogger(__name__)

# Persistence path
_VOCAB_PATH = os.path.join(
    os.path.dirname(os.path.dirname(__file__)),
    "data",
    "vocab_mapping.json",
)


class VocabMapper:
    """
    Bidirectional mapping between product IDs and contiguous indices.

    Index 0 is always reserved for padding (no product).
    Real products start from index 1.
    """

    _id_to_idx: Dict[int, int] = {}
    _idx_to_id: Dict[int, int] = {}
    _next_index: int = 1  # 0 is reserved for padding

    @classmethod
    def build_from_product_ids(cls, product_ids: List[int]):
        """
        Build the vocabulary from a list of known product IDs.
        Preserves existing mappings and only adds new IDs.
        """
        added = 0
        for pid in product_ids:
            if pid not in cls._id_to_idx:
                cls._id_to_idx[pid] = cls._next_index
                cls._idx_to_id[cls._next_index] = pid
                cls._next_index += 1
                added += 1

        if added > 0:
            logger.info(
                "VocabMapper: added %d new product IDs (total vocab size: %d)",
                added,
                cls.vocab_size(),
            )

    @classmethod
    def add_product_id(cls, product_id: int) -> int:
        """Add a single product ID and return its index."""
        if product_id in cls._id_to_idx:
            return cls._id_to_idx[product_id]

        idx = cls._next_index
        cls._id_to_idx[product_id] = idx
        cls._idx_to_id[idx] = product_id
        cls._next_index += 1
        return idx

    @classmethod
    def id_to_index(cls, product_id: int) -> int:
        """
        Convert a product ID to its contiguous index.
        Returns 0 (padding) if the product ID is unknown.
        """
        return cls._id_to_idx.get(product_id, 0)

    @classmethod
    def index_to_id(cls, index: int) -> Optional[int]:
        """Convert an index back to its product ID. Returns None if invalid."""
        return cls._idx_to_id.get(index)

    @classmethod
    def vocab_size(cls) -> int:
        """
        Total vocabulary size including the padding token at index 0.
        This is the value that should be used for nn.Embedding(vocab_size, ...).
        """
        return cls._next_index

    @classmethod
    def contains(cls, product_id: int) -> bool:
        """Check if a product ID is in the vocabulary."""
        return product_id in cls._id_to_idx

    @classmethod
    def save(cls):
        """Persist the vocabulary mapping to disk."""
        try:
            os.makedirs(os.path.dirname(_VOCAB_PATH), exist_ok=True)
            data = {
                "id_to_idx": {str(k): v for k, v in cls._id_to_idx.items()},
                "next_index": cls._next_index,
            }
            with open(_VOCAB_PATH, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False)
            logger.info("VocabMapper saved (%d entries) to %s", len(cls._id_to_idx), _VOCAB_PATH)
        except Exception as e:
            logger.warning("Failed to save VocabMapper: %s", str(e))

    @classmethod
    def load(cls):
        """Load the vocabulary mapping from disk."""
        if not os.path.exists(_VOCAB_PATH):
            logger.info("No vocab mapping file found, starting fresh.")
            return

        try:
            with open(_VOCAB_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)

            cls._id_to_idx = {int(k): v for k, v in data["id_to_idx"].items()}
            cls._idx_to_id = {v: int(k) for k, v in data["id_to_idx"].items()}
            cls._next_index = data["next_index"]
            logger.info(
                "VocabMapper loaded (%d entries) from %s",
                len(cls._id_to_idx),
                _VOCAB_PATH,
            )
        except Exception as e:
            logger.warning("Failed to load VocabMapper: %s", str(e))

    @classmethod
    def reset(cls):
        """Reset the mapper (for testing)."""
        cls._id_to_idx = {}
        cls._idx_to_id = {}
        cls._next_index = 1
