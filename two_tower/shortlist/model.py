"""Independent trainable encoders with a cosine retrieval objective."""
from dataclasses import dataclass

import numpy as np


def encode(x, weights):
    z = np.tanh(x @ weights)
    return z / np.maximum(np.linalg.norm(z, axis=-1, keepdims=True), 1e-12)


def _backward(x, w, encoded, grad):
    z = np.tanh(x @ w)
    norm = np.linalg.norm(z, axis=-1, keepdims=True)
    radial = encoded * np.sum(grad * encoded, axis=-1, keepdims=True)
    dz = (grad - np.where(norm > 1e-12, radial, 0.0)) / np.maximum(norm, 1e-12)
    return x.reshape(-1, x.shape[-1]).T @ (dz * (1 - z**2)).reshape(-1, w.shape[-1])


@dataclass
class Towers:
    user: np.ndarray
    item: np.ndarray

    def scores(self, queries, items):
        return encode(queries, self.user) @ encode(items, self.item).T

    def gradients(self, queries, choices, temperature=0.2):
        """Candidate 0 is the positive. All other columns are sampled alternatives."""
        if temperature <= 0 or choices.shape[1] < 2 or len(choices) != len(queries):
            raise ValueError("Check batch size, number of alternatives and temperature.")
        q, v = encode(queries, self.user), encode(choices, self.item)
        logits = np.einsum("bd,bnd->bn", q, v) / temperature
        logits -= logits.max(axis=1, keepdims=True)
        exp = np.exp(logits)
        probs = exp / exp.sum(axis=1, keepdims=True)
        loss = float(-np.log(probs[:, 0]).mean())
        probs[:, 0] -= 1
        probs /= len(q) * temperature
        dq = np.einsum("bn,bnd->bd", probs, v)
        dv = probs[:, :, None] * q[:, None, :]
        return loss, (_backward(queries, self.user, q, dq),
                      _backward(choices, self.item, v, dv))


def train(queries, choices, width=32, epochs=10, seed=42):
    """Fit the two projections with mini-batch Adam and a fixed training budget."""
    rng = np.random.default_rng(seed)
    dim = queries.shape[1]
    params = [rng.normal(scale=1 / np.sqrt(dim), size=(dim, width)) for _ in range(2)]
    net = Towers(*params)
    m, v = ([np.zeros_like(p) for p in params] for _ in range(2))
    losses, step = [], 0
    for _ in range(epochs):
        order = rng.permutation(len(queries))
        running = 0.0
        for start in range(0, len(order), 64):
            idx = order[start:start + 64]
            loss, grads = net.gradients(queries[idx], choices[idx])
            running += loss * len(idx)
            step += 1
            for i, (p, g) in enumerate(zip(params, grads)):
                m[i] = 0.9 * m[i] + 0.1 * g
                v[i] = 0.999 * v[i] + 0.001 * g**2
                p -= 0.008 * (m[i] / (1 - 0.9**step)) / (np.sqrt(v[i] / (1 - 0.999**step)) + 1e-8)
        losses.append(running / len(order))
    return net, losses
