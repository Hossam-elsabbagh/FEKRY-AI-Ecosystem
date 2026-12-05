if __package__ in (None, ""):
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.acquisition import acquire

if __name__ == "__main__":
    raise SystemExit(acquire("datasets"))
