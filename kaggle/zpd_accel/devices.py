"""CUDA placement for the existing proposal tools."""
from pipeline.hf_tool import HFLMTool
from pipeline.transformer_tool import TransformerTool


def cuda_details(torch):
    """Report the first visible NVIDIA device using the active PyTorch build."""
    if not torch.version.cuda or not torch.cuda.is_available():
        raise RuntimeError("No CUDA device is available to this PyTorch environment")
    properties = torch.cuda.get_device_properties(0)
    try:
        bfloat16 = torch.cuda.is_bf16_supported(including_emulation=False)
    except TypeError:  # Older PyTorch versions had no including_emulation argument.
        bfloat16 = properties.major >= 8 and torch.cuda.is_bf16_supported()
    return {
        "torch_cuda": torch.version.cuda,
        "device": "cuda:0",
        "gpu": properties.name,
        "compute_capability": [properties.major, properties.minor],
        "device_memory_mib": properties.total_memory // (1024 * 1024),
        "native_bfloat16": bool(bfloat16),
    }


class CUDATransformerTool(TransformerTool):
    """Move the loaded model itself to CUDA before running its usual beam search."""

    def __init__(self, **options):
        super().__init__(device="cpu", **options)
        self.model.to("cuda:0")


class _DeviceTokenizer:
    """Move tensor encodings while keeping the tokenizer's text API available."""

    def __init__(self, tokenizer, device):
        self.tokenizer = tokenizer
        self.device = device

    def __getattr__(self, name):
        return getattr(self.tokenizer, name)

    def __call__(self, *args, **kwargs):
        encoded = self.tokenizer(*args, **kwargs)
        return encoded.to(self.device) if kwargs.get("return_tensors") == "pt" else encoded


class CUDAHFLMTool(HFLMTool):
    """Run the existing prompt and beam search with model and tensors on one GPU."""

    def __init__(self, **options):
        super().__init__(**options)
        self.model.to("cuda:0")
        self.tok = _DeviceTokenizer(self.tok, self.model.device)
