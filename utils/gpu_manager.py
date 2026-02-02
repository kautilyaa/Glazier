"""
GPU memory management utilities.
"""

import gc


def clear_gpu_cache():
    """Clear GPU cache if PyTorch/CUDA is available."""
    try:
        import torch
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
            gc.collect()
    except ImportError:
        pass
    except Exception:
        pass


def get_gpu_memory_usage() -> float | None:
    """
    Get current GPU memory usage in MB.
    
    Returns:
        Memory usage in MB, or None if not available
    """
    try:
        import torch
        if torch.cuda.is_available():
            return torch.cuda.memory_allocated() / (1024 ** 2)  # Convert to MB
    except ImportError:
        pass
    except Exception:
        pass
    return None


def get_gpu_memory_total() -> float | None:
    """
    Get total GPU memory in MB.
    
    Returns:
        Total memory in MB, or None if not available
    """
    try:
        import torch
        if torch.cuda.is_available():
            return torch.cuda.get_device_properties(0).total_memory / (1024 ** 2)
    except ImportError:
        pass
    except Exception:
        pass
    return None


def should_switch_to_cpu() -> bool:
    """
    Check if GPU memory is running low and should switch to CPU.
    
    Returns:
        True if GPU memory usage > 90%
    """
    usage = get_gpu_memory_usage()
    total = get_gpu_memory_total()
    
    if usage is None or total is None:
        return False
    
    usage_percent = (usage / total) * 100
    return usage_percent > 90
