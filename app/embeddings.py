"""Local feature-hashing embeddings.

Each token sets a signed coordinate in a fixed vector (the hashing trick).
Vectors are L2-normalized so cosine similarity is a dot product. The index
is deterministic and does not call an external model service, which keeps
``docker compose up`` offline after the image is built.
"""

from __future__ import annotations

import hashlib

import numpy as np

from app.textutil import tokenize

DIM = 384


def embed(text: str) -> np.ndarray:
    vector = np.zeros(DIM, dtype=np.float64)
    for token in tokenize(text):
        digest = hashlib.sha256(token.encode("utf-8")).digest()
        bucket = int.from_bytes(digest[:4], "little") % DIM
        sign = 1.0 if digest[4] % 2 == 0 else -1.0
        vector[bucket] += sign
    norm = np.linalg.norm(vector)
    if norm > 0:
        vector /= norm
    return vector


def embed_section(title: str, section: str, text: str) -> np.ndarray:
    # The heading is repeated so the section name weighs more than body words.
    return embed(f"{title}\n{section}\n{section}\n{text}")
