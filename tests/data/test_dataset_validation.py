import io
import tarfile

from scripts import acquisition, validate_datasets
from scripts.common import read, write


def test_dataset_validation_preserves_extracted_members(tmp_path, monkeypatch):
    raw = tmp_path / "data/raw/massive"
    raw.mkdir(parents=True)
    archive_path = raw / "demo.tar"
    license_text = b"Synthetic fixture license"
    with tarfile.open(archive_path, "w") as archive:
        item = tarfile.TarInfo("1.0/LICENSE")
        item.size = len(license_text)
        archive.addfile(item, io.BytesIO(license_text))
    acquisition.extract_archive(archive_path, raw / "release")
    monkeypatch.setattr(acquisition, "ROOT", tmp_path)
    monkeypatch.setattr(validate_datasets, "ROOT", tmp_path)
    monkeypatch.setattr(validate_datasets, "MANIFESTS", tmp_path / "manifests")
    monkeypatch.setattr(
        validate_datasets, "inspect", lambda: [{"id": "DS-01", "status": "INSPECTED"}]
    )
    registry = tmp_path / "manifests/dataset_registry.json"
    write(
        registry,
        [
            {
                "id": "DS-01",
                "key": "massive",
                "archive": "demo.tar",
                "extract_only": ["LICENSE"],
                "download_status": "DOWNLOADED",
                "local_path": "data/raw/massive",
                "files": [acquisition.record(archive_path, "local_sha256")],
            }
        ],
    )
    for _ in range(2):
        assert validate_datasets.validate()[0]["validation_status"] == "PASSED"
        assert len(read(registry)[0]["extracted_files"]) == 1
        assert (raw / "release/1.0/LICENSE").read_bytes() == license_text
