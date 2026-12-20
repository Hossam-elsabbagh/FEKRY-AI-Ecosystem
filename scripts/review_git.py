if __package__ in (None, ""):
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

"""Check the local Phase 01 change set for scope and tracked artifacts."""
import re
import subprocess
from pathlib import PurePosixPath

from scripts.common import RESULTS, ROOT, write

SCOPE = {
    ".github",
    ".vscode",
    "configs",
    "contracts",
    "data",
    "docs",
    "experiments",
    "ml",
    "models",
    "scripts",
    "tests",
    ".env.example",
    ".gitignore",
    "README.md",
    "pyproject.toml",
    "requirements-ci.txt",
    "requirements.txt",
    "requirements-dev.txt",
    "requirements-ml.txt",
    "requirements-speech.txt",
}
CREDENTIAL = re.compile(
    r"gh[pousr]_[a-zA-Z0-9]{30,}|github_pat_[A-Za-z0-9_]{50,}|"
    r"hf_[A-Za-z0-9]{25,}|-----BEGIN (?:RSA |OPENSSH |EC )?PRIVATE KEY-----|"
    r"AKIA[A-Z0-9]{16}"
)
BINARY_SUFFIXES = {
    ".bin",
    ".safetensors",
    ".gguf",
    ".onnx",
    ".wav",
    ".flac",
    ".zip",
    ".parquet",
    ".xlsx",
    ".traineddata",
    ".pt",
    ".pth",
    ".tar",
    ".gz",
    ".pdf",
    ".docx",
    ".pptx",
}


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT).decode("utf-8")


def review():
    files = set(
        git("ls-files", "-z", "--modified", "--others", "--exclude-standard").split("\0")
    ) - {""}
    files.update(git("diff", "--cached", "--name-only", "-z").split("\0"))
    files.discard("")
    issues = []
    for name in sorted(files):
        relative = PurePosixPath(name)
        path = ROOT / name
        if relative.parts[0] not in SCOPE:
            issues.append(f"Unexpected scope: {name}")
        if relative.suffix.lower() in BINARY_SUFFIXES or any(
            word.casefold() in {"private", "consent", ".cache", ".venv"} for word in relative.parts
        ):
            issues.append(f"Unexpected local artifact: {name}")
        if not path.is_file():
            continue
        if path.stat().st_size > 2_000_000:
            issues.append(f"File exceeds 2 MB: {name}")
            continue
        try:
            content = path.read_text(encoding="utf-8-sig")
        except UnicodeError:
            issues.append(f"Unexpected non-text file: {name}")
            continue
        if path != Path(__file__) and CREDENTIAL.search(content):
            issues.append(f"Potential credential pattern: {name}")
    diff = subprocess.run(["git", "diff", "--check"], cwd=ROOT, capture_output=True, check=False)
    if diff.returncode:
        issues.append("git diff --check failed")
    tracked_artifacts = [
        name
        for name in git("ls-files", "-z").split("\0")
        if name.startswith(
            ("data/raw/", "data/processed/", "models/pretrained/", "models/quantized/")
        )
        and PurePosixPath(name).name not in {".gitkeep", "README.md"}
    ]
    issues.extend(f"Tracked acquired artifact: {path}" for path in tracked_artifacts)
    report = {
        "status": "FAILED" if issues else "PASSED",
        "changes": sorted(files),
        "issues": issues,
        "tracked_acquired_artifacts": tracked_artifacts,
        "detail": "Checked changed and untracked file scope, size, credential patterns, tracked artifact paths and diff whitespace.",
    }
    write(RESULTS / "git_review.json", report)
    print(f"Git review {report['status']}: {len(files)} changed or new files")
    for issue in issues:
        print(issue)
    return int(bool(issues))


if __name__ == "__main__":
    raise SystemExit(review())
