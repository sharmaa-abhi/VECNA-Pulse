"""Host hardware profiler for the Hardware-Adaptive Engine."""

import ctypes
import os
import platform
from typing import Any, Dict

from .acoustic import find_model_paths


def _total_ram_gb() -> float:
    try:
        if platform.system() == "Windows":
            class MEMORYSTATUSEX(ctypes.Structure):
                _fields_ = [
                    ("dwLength", ctypes.c_ulong),
                    ("dwMemoryLoad", ctypes.c_ulong),
                    ("ullTotalPhys", ctypes.c_ulonglong),
                    ("ullAvailPhys", ctypes.c_ulonglong),
                    ("ullTotalPageFile", ctypes.c_ulonglong),
                    ("ullAvailPageFile", ctypes.c_ulonglong),
                    ("ullTotalVirtual", ctypes.c_ulonglong),
                    ("ullAvailVirtual", ctypes.c_ulonglong),
                    ("sullAvailExtendedVirtual", ctypes.c_ulonglong),
                ]

            stat = MEMORYSTATUSEX()
            stat.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
            ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(stat))
            return round(stat.ullTotalPhys / (1024 ** 3), 1)

        return round(
            os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / (1024 ** 3), 1
        )
    except Exception:
        return 8.0


def _gpu_description() -> str:
    try:
        import onnxruntime as ort

        providers = ort.get_available_providers()
        if "CUDAExecutionProvider" in providers:
            return "NVIDIA CUDA (ONNX Runtime)"
        if "DmlExecutionProvider" in providers:
            return "DirectML GPU (ONNX Runtime)"
        if "CoreMLExecutionProvider" in providers:
            return "Apple Silicon Neural Engine"
    except Exception:
        pass
    return "Standard Host Compute"


def collect_hardware_info() -> Dict[str, Any]:
    """Detect CPU, RAM, GPU acceleration, ONNX models, and a recommended tier."""
    cores = os.cpu_count() or 4
    total_ram_gb = _total_ram_gb()
    gpu_desc = _gpu_description()
    sv_model, _, vad_model = find_model_paths()

    if cores >= 8 and total_ram_gb >= 12:
        rec_tier = "HIGH_END"
    elif cores <= 4 or total_ram_gb <= 4:
        rec_tier = "LOW_END"
    else:
        rec_tier = "MID_RANGE"

    return {
        "status": "online",
        "host_os": f"{platform.system()} {platform.release()}",
        "cpu_arch": platform.machine(),
        "cpu_cores": cores,
        "cpu_processor": platform.processor() or "Multi-Core Host CPU",
        "ram_total_gb": total_ram_gb,
        "gpu_accelerator": gpu_desc,
        "models_detected": {
            "sense_voice_onnx": bool(sv_model),
            "silero_vad_onnx": bool(vad_model),
        },
        "recommended_tier": rec_tier,
    }
