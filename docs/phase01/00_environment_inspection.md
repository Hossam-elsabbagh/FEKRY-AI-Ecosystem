# Windows environment

Windows 11 Home x64 build 26300. Intel Core i5-1135G7, 4 cores and 8 threads. The first probe measured 7.80 GiB installed and 0.84 GiB free RAM. Intel Iris Xe reported a 1 GiB adapter value via WMI. This is an integrated GPU sharing system memory. NVIDIA tooling was absent, so the plan uses PyTorch CPU. D: had 6.48 GiB free at inspection.

Python 3.11 and 3.10, Git 2.51.0, VS Code 1.148.0 and Chrome were detected. The preflight found no project venv, Hugging Face token in the standard location or environment, or Tesseract executable on PATH. Public GitHub access was verified against the configured project remote.

[Hardware profile](../../experiments/results/hardware_profile.json)
