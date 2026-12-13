"""Apply a temporary additive intervention to one PyTorch-style decoder block."""
from contextlib import contextmanager
from math import isfinite


@contextmanager
def steer(block, direction, strength: float):
    """Use with a one-dimensional tensor and an explicit decoder block.

    The caller owns the model and any inference context. The hook affects every
    forward pass on this block while active. Use an isolated model or serialize
    access. No model is loaded here.
    """
    if not isfinite(strength):
        raise ValueError("Strength must be finite.")
    if strength == 0:
        yield
        return
    if direction.ndim != 1 or not direction.numel() or not direction.isfinite().all().item():
        raise ValueError("Expected a finite, nonempty direction vector.")
    vector = direction.detach().clone()

    def add_direction(_module, _args, output):
        hidden = output[0] if isinstance(output, tuple) else output
        if hidden.ndim != 3 or hidden.shape[-1] != vector.numel():
            raise ValueError("Block output and direction have incompatible shapes.")
        delta = vector.to(device=hidden.device, dtype=hidden.dtype)
        updated = hidden + strength * delta
        return (updated, *output[1:]) if isinstance(output, tuple) else updated

    handle = block.register_forward_hook(add_direction)
    try:
        yield
    finally:
        handle.remove()
