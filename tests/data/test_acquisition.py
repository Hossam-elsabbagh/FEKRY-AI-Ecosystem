import hashlib
import subprocess
import tarfile
import zipfile
from unittest.mock import MagicMock, Mock

import pytest
import requests

from scripts import acquisition


@pytest.mark.parametrize(
    "name",
    [
        "../escape",
        "C:/escape",
        "nested/file:stream",
        "/abs",
        "nested\\escape",
        "nested/CON.txt",
        "nested/.. /escape",
    ],
)
def test_archive_paths(name, tmp_path):
    with pytest.raises(ValueError):
        acquisition.safe_path(tmp_path, name)


def test_unsafe_tar_link(tmp_path):
    path = tmp_path / "archive.tar"
    with tarfile.open(path, "w") as archive:
        entry = tarfile.TarInfo("link")
        entry.type = tarfile.SYMTYPE
        entry.linkname = "../outside"
        archive.addfile(entry)
    with pytest.raises(ValueError):
        acquisition.extract_archive(path, tmp_path / "destination")
    assert not (tmp_path / "destination").exists()


def test_zip_extraction(tmp_path):
    path = tmp_path / "archive.zip"
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("safe/one.txt", "download")
    acquisition.extract_archive(path, tmp_path / "destination")
    assert (tmp_path / "destination/safe/one.txt").read_text() == "download"


def test_nonduplicating_verified_download(tmp_path, monkeypatch):
    monkeypatch.setattr(acquisition, "ROOT", tmp_path)
    data = b"synthetic-test-data"
    digest = hashlib.sha256(data).hexdigest()
    path = tmp_path / "artifact"
    path.write_bytes(data)
    session = Mock()
    assert (
        acquisition.download(session, {"sha256": digest, "bytes": len(data)}, path)["sha256"]
        == digest
    )
    session.get.assert_not_called()


def test_resume(tmp_path, monkeypatch):
    monkeypatch.setattr(acquisition, "ROOT", tmp_path)
    data = b"abcde"
    spec = {
        "sha256": hashlib.sha256(data).hexdigest(),
        "bytes": 5,
        "url": "https://example.org/file",
    }
    destination = tmp_path / "file"
    destination.with_suffix(".part").write_bytes(data[:2])
    response = Mock(status_code=206, headers={"Content-Range": "bytes 2-4/5"})
    response.iter_content.return_value = [data[2:]]
    session = Mock()
    session.get.return_value = MagicMock()
    session.get.return_value.__enter__.return_value = response
    assert acquisition.download(session, spec, destination)["bytes"] == 5
    assert session.get.call_args.kwargs["headers"]["Range"] == "bytes=2-"
    assert destination.read_bytes() == data


def test_download_error_and_no_final_file(tmp_path, monkeypatch):
    monkeypatch.setattr(acquisition.time, "sleep", Mock())
    session = Mock()
    session.get.side_effect = requests.Timeout()
    path = tmp_path / "missing"
    with pytest.raises(OSError, match="after retries"):
        acquisition.download(session, {"url": "https://example.org/missing"}, path)
    assert session.get.call_count == 3
    assert not path.exists()


@pytest.mark.parametrize(
    "path",
    [
        ".env",
        ".venv/python.exe",
        "data/raw/massive/payload.tar.gz",
        "models/pretrained/nlu/model.bin",
        "models/quantized/asr/weights.bin",
        "data/custom/speech/consent/record.json",
        "data/processed/rows.json",
    ],
)
def test_sensitive_paths_are_ignored(path):
    assert (
        subprocess.run(
            ["git", "check-ignore", "--no-index", "--quiet", path], check=False
        ).returncode
        == 0
    )


@pytest.mark.parametrize(
    "path",
    [
        ".env.example",
        "data/custom/commands/samples.jsonl",
        "data/manifests/dataset_registry.json",
        "ml/__init__.py",
    ],
)
def test_deliverables_remain_trackable(path):
    assert (
        subprocess.run(
            ["git", "check-ignore", "--no-index", "--quiet", path], check=False
        ).returncode
        == 1
    )
