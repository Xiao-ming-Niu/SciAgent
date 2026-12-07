"""Print a compact report of the local development environment."""

from __future__ import annotations

import importlib
import os
import platform
import sys
from pathlib import Path


def _package_version(name: str) -> str:
    try:
        module = importlib.import_module(name)
    except Exception:
        return "not installed"
    return getattr(module, "__version__", "unknown")


def collect_environment() -> dict[str, str]:
    report: dict[str, str] = {
        "python": sys.version.split()[0],
        "executable": sys.executable,
        "platform": platform.platform(),
        "cwd": str(Path.cwd()),
        "sciagent": _package_version("sciagent"),
        "pydantic": _package_version("pydantic"),
        "httpx": _package_version("httpx"),
    }

    api_key = os.environ.get("SCIAGENT_DEEPSEEK_API_KEY")
    report["deepseek_api_key"] = "set" if api_key else "not set"

    try:
        import torch
    except Exception:
        report["torch"] = "not installed"
        report["cuda_available"] = "unknown"
    else:
        report["torch"] = torch.__version__
        report["cuda_available"] = str(torch.cuda.is_available())
        if torch.cuda.is_available():
            report["cuda_device"] = torch.cuda.get_device_name(0)
            props = torch.cuda.get_device_properties(0)
            report["cuda_vram_gib"] = f"{props.total_memory / 1024**3:.2f}"

    return report


def main() -> None:
    for key, value in collect_environment().items():
        print(f"{key:16} {value}")


if __name__ == "__main__":
    main()
