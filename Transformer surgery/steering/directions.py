"""Estimate a direction for each audience at each transformer layer."""
from dataclasses import dataclass

import numpy as np
from numpy.typing import ArrayLike, NDArray


@dataclass(frozen=True)
class Fit:
    vectors: NDArray[np.float64]  # audience, layer, hidden dimension
    scores: NDArray[np.float64]   # layer

    @property
    def layer(self) -> int:
        """Choose the first maximum, including in the event of an exact tie."""
        return int(np.argmax(self.scores))


def fit(states: ArrayLike) -> Fit:
    """Fit equally weighted audiences to matched topics.

    Input shape is [audience, topic, layer, hidden dimension]. Each observation
    is a mean over response tokens, excluding the prompt. A coincident centroid
    has a zero direction. Scores use the original notebook's two stabilizers.
    """
    x = np.asarray(states, dtype=np.float64)
    if x.ndim != 4 or min(x.shape[:2]) < 2 or not all(x.shape[2:]):
        raise ValueError("Expected [audiences >= 2, topics >= 2, layers, width].")
    if not np.isfinite(x).all():
        raise ValueError("Hidden states must be finite.")
    centroids = x.mean(axis=1)
    offsets = centroids - centroids.mean(axis=0, keepdims=True)
    norms = np.linalg.norm(offsets, axis=-1, keepdims=True)
    vectors = offsets / (norms + 1e-12)
    between = np.square(offsets).sum(axis=-1).mean(axis=0)
    within = np.square(x - centroids[:, None]).sum(axis=-1).mean(axis=(0, 1))
    return Fit(vectors, between / (within + 1e-8))
