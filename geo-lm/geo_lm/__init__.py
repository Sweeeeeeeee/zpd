from importlib import import_module

from .config import ModelConfig
from .tokenizer import GeoTokenizer, normalize

__all__ = [
    "ModelConfig", "GeoTransformer", "Hypothesis", "create_model", "pick_device",
    "GeoTokenizer", "normalize", "save_checkpoint", "load_checkpoint",
]


def __getattr__(name):
    """Keep configuration and tokenizer tools usable before PyTorch is installed."""
    if name in {"GeoTransformer", "Hypothesis", "create_model", "pick_device"}:
        module = import_module(".model", __name__)
    elif name in {"load_checkpoint", "save_checkpoint"}:
        module = import_module(".checkpoint", __name__)
    else:
        raise AttributeError(name)
    return getattr(module, name)
