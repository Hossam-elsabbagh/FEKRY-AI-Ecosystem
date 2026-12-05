if __package__ in (None, ""):
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import argparse
import os
import shutil
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

import requests

from scripts.acquisition import download, extract_archive, publish
from scripts.common import CACHE, config, read, write


def extract_tesseract(archive, destination):
    if (destination / "tesseract.exe").is_file():
        return
    seven_zip = shutil.which("7z") or Path(
        os.environ.get("ProgramFiles", "C:/Program Files"), "7-Zip", "7z.exe"
    )
    if not Path(seven_zip).is_file():
        raise OSError("7-Zip is needed to extract the Tesseract release without installing it")
    with TemporaryDirectory(dir=destination.parent) as directory:
        staged = Path(directory) / "tesseract"
        subprocess.run(
            [
                str(seven_zip),
                "e",
                str(archive),
                f"-o{staged}",
                "tesseract.exe",
                "*.dll",
                r"-x!$PLUGINSDIR\*",
                "-y",
            ],
            check=True,
            capture_output=True,
            timeout=60,
        )
        if not (staged / "tesseract.exe").is_file():
            raise OSError("Tesseract executable was absent from the release archive")
        publish(staged, destination)


def main():
    parser = argparse.ArgumentParser(
        description="Install optional portable smoke runtimes in .cache"
    )
    parser.add_argument(
        "runtimes", nargs="*", help="llama_cpp, whisper_cpp, speech_sample, or tesseract"
    )
    args = parser.parse_args()
    specs = config("native_smoke")
    unknown = set(args.runtimes) - specs.keys()
    if unknown:
        parser.error(f"Unknown artifact: {', '.join(sorted(unknown))}")
    folder = CACHE / "smoke"
    registry = folder / "runtime_files.json"
    files = read(registry, {})
    with requests.Session() as session:
        for key in args.runtimes or (name for name in specs if name != "tesseract"):
            spec = specs[key]
            if key == "speech_sample":
                path = folder / "jfk.wav"
            elif key == "tesseract":
                path = folder / "tesseract-5.5.3.exe"
            else:
                path = folder / f"{key.replace('_', '-')}.zip"
            files[key] = download(session, spec, path, files.get(key))
            if key == "tesseract":
                extract_tesseract(path, folder / "tesseract")
            elif key != "speech_sample":
                extract_archive(path, path.with_suffix(""))
            print(key, files[key]["bytes"], files[key]["sha256"], flush=True)
    write(registry, files)


if __name__ == "__main__":
    main()
