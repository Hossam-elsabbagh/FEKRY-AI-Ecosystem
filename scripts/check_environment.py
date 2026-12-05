if __package__ in (None, ""):
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import importlib
import importlib.metadata
import platform
import subprocess
import sys
from pathlib import Path

from scripts.common import RESULTS, ROOT, write

IMPORTS = dict(
    zip(
        [
            "numpy",
            "pandas",
            "scipy",
            "pyarrow",
            "datasets",
            "huggingface_hub",
            "requests",
            "yaml",
            "tqdm",
            "regex",
            "rapidfuzz",
            "psutil",
            "sklearn",
            "joblib",
            "torch",
            "transformers",
            "accelerate",
            "safetensors",
            "sentencepiece",
            "tokenizers",
            "librosa",
            "soundfile",
            "jiwer",
            "onnx",
            "onnxruntime",
            "PIL",
            "cv2",
            "pytesseract",
            "jupyterlab",
            "matplotlib",
            "seaborn",
            "pytest",
            "pytest_cov",
            "jsonschema",
            "pypdf",
            "openpyxl",
        ],
        [
            "numpy",
            "pandas",
            "scipy",
            "pyarrow",
            "datasets",
            "huggingface-hub",
            "requests",
            "PyYAML",
            "tqdm",
            "regex",
            "rapidfuzz",
            "psutil",
            "scikit-learn",
            "joblib",
            "torch",
            "transformers",
            "accelerate",
            "safetensors",
            "sentencepiece",
            "tokenizers",
            "librosa",
            "soundfile",
            "jiwer",
            "onnx",
            "onnxruntime",
            "pillow",
            "opencv-python-headless",
            "pytesseract",
            "jupyterlab",
            "matplotlib",
            "seaborn",
            "pytest",
            "pytest-cov",
            "jsonschema",
            "pypdf",
            "openpyxl",
        ],
    )
)


def check():
    versions = {}
    errors = {}
    for module, package in IMPORTS.items():
        try:
            importlib.import_module(module)
            versions[package] = importlib.metadata.version(package)
        except Exception as error:  # noqa: BLE001 - record import or native runtime failures
            errors[package] = f"{type(error).__name__}: {error}"
    pip = subprocess.run(
        [sys.executable, "-m", "pip", "check"],
        capture_output=True,
        text=True,
        check=False,
    )
    freeze = subprocess.check_output([sys.executable, "-m", "pip", "freeze", "--all"], text=True)
    (RESULTS / "requirements-windows-cpu.lock.txt").write_text(
        "--extra-index-url https://download.pytorch.org/whl/cpu\n" + freeze, encoding="utf-8"
    )
    versions["ruff"] = importlib.metadata.version("ruff")
    details = {"torch_cpu": None, "cuda_available": None, "onnx_providers": None}
    if "torch" in versions:
        import torch

        try:
            with torch.inference_mode():
                details["torch_cpu"] = (torch.tensor([[2.0]]) @ torch.tensor([[3.0]])).item() == 6
            details["cuda_available"] = torch.cuda.is_available()
        except Exception as error:  # noqa: BLE001 - record import or native runtime failures
            errors["torch_cpu"] = str(error)
    if "onnxruntime" in versions:
        import onnxruntime

        details["onnx_providers"] = onnxruntime.get_available_providers()
        try:
            import numpy as np
            from onnx import TensorProto, helper

            inputs = [
                helper.make_tensor_value_info(name, TensorProto.FLOAT, [1]) for name in ("a", "b")
            ]
            output = helper.make_tensor_value_info("c", TensorProto.FLOAT, [1])
            graph = helper.make_graph(
                [helper.make_node("Add", ["a", "b"], ["c"])], "cpu-smoke", inputs, [output]
            )
            model = helper.make_model(
                graph, opset_imports=[helper.make_opsetid("", 13)], ir_version=8
            )
            options = onnxruntime.SessionOptions()
            options.intra_op_num_threads = 1
            session = onnxruntime.InferenceSession(
                model.SerializeToString(), options, providers=["CPUExecutionProvider"]
            )
            result = session.run(None, {"a": np.float32([2]), "b": np.float32([3])})
            details["onnx_cpu"] = result[0].item() == 5
        except Exception as error:  # noqa: BLE001 - record any native runtime failure
            errors["onnx_cpu"] = str(error)
    report = {
        "status": "PASSED" if not errors and pip.returncode == 0 else "PARTIAL",
        "python": platform.python_version(),
        "platform": platform.system(),
        "project_venv": Path(sys.executable).is_relative_to(ROOT / ".venv"),
        "versions": versions,
        "missing_or_broken": errors,
        "pip_check": (pip.stdout + pip.stderr).strip(),
        **details,
    }
    write(RESULTS / "environment_validation.json", report)
    print({key: value for key, value in report.items() if key != "versions"})
    return report


if __name__ == "__main__":
    raise SystemExit(check()["status"] != "PASSED")
