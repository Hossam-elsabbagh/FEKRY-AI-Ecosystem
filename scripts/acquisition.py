"""Download pinned artifacts and validate them before publishing local files."""

import argparse
import hashlib
import re
import shutil
import stat
import tarfile
import time
import zipfile
from contextlib import ExitStack
from datetime import UTC, datetime
from pathlib import Path, PurePosixPath
from tempfile import TemporaryDirectory

import requests

from scripts.common import CACHE, ROOT, config, read, write


def sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def safe_path(root, relative):
    parts = relative.rstrip("/").split("/")
    path = PurePosixPath(relative)
    for part in parts:
        if (
            part in {"", ".", ".."}
            or re.search(r'[<>:"\\|?*\x00-\x1f]', part)
            or part.endswith((" ", "."))
            or re.fullmatch(
                r"(?:con|prn|aux|nul|com[1-9¹²³]|lpt[1-9¹²³])(?:\..*)?", part, re.IGNORECASE
            )
        ):
            raise ValueError(f"Unsafe artifact path: {relative!r}")
    result = root.joinpath(*parts)
    if path.is_absolute() or not result.resolve().is_relative_to(root.resolve()):
        raise ValueError(f"Artifact path escapes destination: {relative!r}")
    return result


def require_space(path, size):
    reserve = config("environment")["minimum_free_bytes"]
    if shutil.disk_usage(path).free < size + reserve:
        raise OSError(f"Need {size:,} bytes plus {reserve:,} bytes reserved on the drive")


def record(path, verification, publisher_sha256=None):
    return {
        "path": path.relative_to(ROOT).as_posix(),
        "bytes": path.stat().st_size,
        "sha256": sha256(path),
        "integrity": verification,
        "publisher_sha256": publisher_sha256,
    }


def publish(source, destination):
    # Windows antivirus or file indexing can briefly hold a completed transfer open.
    for attempt in range(5):
        try:
            source.replace(destination)
            return
        except PermissionError as error:
            if getattr(error, "winerror", None) not in {5, 32} or attempt == 4:
                raise
            time.sleep(0.15 * (attempt + 1))


def download(session, spec, destination, previous=None):
    """Resume an incomplete file only when a pinned response honors HTTP Range."""
    destination.parent.mkdir(parents=True, exist_ok=True)
    expected = spec.get("sha256")
    size = spec.get("bytes")
    if destination.is_file():
        digest = expected or (previous or {}).get("sha256")
        if (
            digest
            and sha256(destination) == digest
            and (size is None or destination.stat().st_size == size)
        ):
            return record(destination, "publisher_sha256" if expected else "local_sha256", expected)
        raise OSError(f"Existing file has no matching verified digest: {destination.name}")

    part = destination.with_name(destination.name + ".part")
    for attempt in range(3):
        start = part.stat().st_size if part.exists() else 0
        if size is not None and start > size:
            part.unlink()
            start = 0
        if size is not None and start == size and part.exists():
            if not expected or sha256(part) == expected:
                break
            part.unlink()
            start = 0
        headers = {"Accept-Encoding": "identity"}
        if start:
            headers["Range"] = f"bytes={start}-"
        try:
            with session.get(
                spec["url"], headers=headers, stream=True, timeout=(15, 90)
            ) as response:
                if response.status_code in {401, 403, 451}:
                    raise PermissionError(
                        f"Provider returned HTTP {response.status_code} for {destination.name}"
                    )
                response.raise_for_status()
                if response.status_code == 206:
                    match = re.fullmatch(
                        r"bytes (\d+)-(\d+)/(\d+)", response.headers.get("Content-Range", "")
                    )
                    if not match or int(match[1]) != start:
                        raise OSError("Provider returned an unexpected byte range")
                    total = int(match[3])
                else:
                    start = 0
                    total = int(response.headers.get("Content-Length", 0))
                if size is not None and total and total != size:
                    raise OSError("Provider length disagrees with published file size")
                require_space(destination.parent, max((size or total) - start, 0))
                with part.open("ab" if start else "wb") as stream:
                    for chunk in response.iter_content(1024 * 1024):
                        stream.write(chunk)
                        if not total and size is None:
                            require_space(destination.parent, 0)
                if (size or total) and part.stat().st_size != (size or total):
                    raise requests.ConnectionError("Incomplete response")
                break
        except requests.RequestException as error:
            if attempt == 2 or getattr(error.response, "status_code", 500) in {404, 410}:
                status = getattr(error.response, "status_code", None)
                raise OSError(
                    f"{destination.name}: HTTP {status}"
                    if status
                    else f"{destination.name}: {type(error).__name__} after retries"
                ) from None
            time.sleep(2**attempt)
    if expected and sha256(part) != expected:
        part.unlink()
        raise OSError(f"Publisher SHA-256 mismatch: {destination.name}")
    publish(part, destination)
    return record(destination, "publisher_sha256" if expected else "local_sha256", expected)


def extract_archive(archive, destination, wanted=None):
    """Accept only plain files/directories, preflight all paths, then stage extraction."""
    is_zip = zipfile.is_zipfile(archive)
    with zipfile.ZipFile(archive) if is_zip else tarfile.open(archive) as container:
        members = container.infolist() if is_zip else container.getmembers()
        selected = []
        seen = set()
        for member in members:
            if is_zip:
                name, size, directory = member.filename, member.file_size, member.is_dir()
                mode = stat.S_IFMT(member.external_attr >> 16)
                regular = mode in {0, stat.S_IFREG, stat.S_IFDIR}
            else:
                name, size, directory = member.name, member.size, member.isdir()
                regular = directory or member.isfile()
            path = safe_path(destination, name)
            relative = path.relative_to(destination).as_posix()
            key = relative.casefold()
            if not regular or key in seen:
                raise ValueError(f"Unsafe or duplicate archive member: {name!r}")
            seen.add(key)
            if not directory and (wanted is None or path.name in wanted):
                selected.append((member, relative, size))
        if destination.exists():
            for _, relative, _ in selected:
                if not (destination / relative).is_file():
                    raise OSError("Existing extraction is incomplete")
            return
        require_space(destination.parent, sum(size for _, _, size in selected))
        with TemporaryDirectory(dir=destination.parent) as staging:
            staged = Path(staging) / "extracted"
            staged.mkdir()
            for member, relative, _ in selected:
                target = safe_path(staged, relative)
                target.parent.mkdir(parents=True, exist_ok=True)
                with ExitStack() as readers, target.open("xb") as stream:
                    source = readers.enter_context(
                        container.open(member) if is_zip else container.extractfile(member)
                    )
                    shutil.copyfileobj(source, stream)
            publish(staged, destination)


def hub_files(entry, session):
    from huggingface_hub import HfApi, get_token, hf_hub_url
    from huggingface_hub.errors import HfHubHTTPError

    repo_type = "dataset" if entry.get("hf_dataset") else "model"
    repo = entry.get("hf_dataset") or entry["hf_model"]
    token = get_token() if repo_type == "dataset" else None
    if repo_type == "dataset" and not token:
        import os

        original_token = Path(
            os.environ.get("HF_TOKEN_PATH", Path.home() / ".cache/huggingface/token")
        )
        token = (
            original_token.read_text(encoding="utf-8").strip() if original_token.is_file() else None
        )
    if repo_type == "dataset" and not token:
        raise PermissionError(entry["access"])
    selected = [item["name"] for item in entry["files"]]
    try:
        api = HfApi(token=token or False)
        metadata = api.get_paths_info(
            repo, selected, revision=entry["revision"], repo_type=repo_type
        )
    except HfHubHTTPError as error:
        if error.response.status_code in {401, 403}:
            raise PermissionError("Hugging Face access is unavailable for this account") from None
        raise OSError(f"Hugging Face metadata HTTP {error.response.status_code}") from None
    if token:
        session.headers["Authorization"] = f"Bearer {token}"
    if {item.path for item in metadata} != set(selected):
        raise OSError("One or more pinned source files are unavailable")
    return [
        {
            "name": item.path,
            "bytes": item.size,
            "sha256": item.lfs.sha256 if item.lfs else None,
            "url": hf_hub_url(repo, item.path, repo_type=repo_type, revision=entry["revision"]),
        }
        for item in sorted(metadata, key=lambda item: item.size)
    ]


def acquire(kind):
    from filelock import FileLock

    CACHE.mkdir(exist_ok=True)
    with FileLock(str(CACHE / f"{kind}.lock"), timeout=5):
        return acquire_locked(kind)


def acquire_locked(kind):
    parser = argparse.ArgumentParser(description=f"Acquire registered {kind}")
    parser.add_argument("ids", nargs="*", help="Registry IDs or short keys")
    parser.add_argument("--list", action="store_true")
    args = parser.parse_args()
    entries = config(kind)[kind]
    aliases = {name: entry["id"] for entry in entries for name in (entry["id"], entry["key"])}
    if args.list:
        for entry in entries:
            print(entry["id"], entry["key"], entry["revision"], entry["access"])
        return 0
    unknown = set(args.ids) - aliases.keys()
    if unknown:
        parser.error(f"Unknown IDs: {', '.join(sorted(unknown))}")
    selected = {aliases[item] for item in args.ids}
    base = ROOT / ("data" if kind == "datasets" else "models") / "manifests"
    registry = base / f"{kind[:-1]}_registry.json"
    previous = {row["id"]: row for row in read(registry, [])}
    records = []
    failed = False
    for entry in entries:
        old = previous.get(entry["id"], {})
        if old.get("revision") != entry["revision"]:
            old = {}
        row = {
            **entry,
            "files": [item for item in old.get("files", []) if "path" in item],
            "download_status": old.get("download_status", "NOT STARTED"),
            "downloaded_at": old.get("downloaded_at"),
            "detail": old.get("detail"),
            "bytes": old.get("bytes", 0),
            "actual_record_count": old.get("actual_record_count"),
            "splits": old.get("splits"),
            "validation_status": old.get("validation_status", "NOT RUN"),
        }
        records.append(row)
        run = entry["id"] in selected if selected else entry["priority"] != "optional"
        if not run or entry.get("manual_only"):
            if not entry.get("files"):
                row.update(
                    download_status="BLOCKED" if entry.get("manual_only") else "NOT STARTED",
                    detail=entry["access"],
                )
            continue
        base_path = ROOT / entry["local_path"]
        base_path.mkdir(parents=True, exist_ok=True)
        verified = {item["path"]: item for item in row["files"]}
        obtained = []
        row["validation_status"] = "NOT RUN"
        try:
            if not entry.get("files"):
                raise PermissionError(entry["access"])
            with requests.Session() as session:
                files = (
                    hub_files(entry, session)
                    if entry.get("hf_model") or entry.get("hf_dataset")
                    else entry["files"]
                )
                for spec in files:
                    path = safe_path(base_path, spec["name"])
                    print(f"{entry['id']} {path.name}", flush=True)
                    try:
                        item = download(
                            session, spec, path, verified.get(path.relative_to(ROOT).as_posix())
                        )
                    except Exception:
                        row["files"] = obtained + [
                            rec for rec in row["files"] if rec not in obtained
                        ]
                        raise
                    obtained.append(item)
                    row["files"] = obtained
            if entry.get("archive"):
                extract_archive(
                    base_path / entry["archive"],
                    base_path / "release",
                    set(entry["extract_only"]) if entry.get("extract_only") else None,
                )
            status = "DOWNLOADED"
            row.update(
                download_status=status,
                detail=None,
                downloaded_at=row["downloaded_at"] or datetime.now(UTC).isoformat(),
            )
        except PermissionError as error:
            status = "PARTIALLY DOWNLOADED" if kind == "datasets" and row["files"] else "BLOCKED"
            row.update(download_status=status, detail=str(error))
            failed |= bool(selected)
        except (
            OSError,
            ValueError,
            ImportError,
            requests.RequestException,
            tarfile.TarError,
            zipfile.BadZipFile,
        ) as error:
            status = "PARTIALLY DOWNLOADED" if kind == "datasets" and row["files"] else "FAILED"
            row.update(download_status=status, detail=str(error))
            failed = True
        row["bytes"] = sum(item["bytes"] for item in row["files"])
        print(f"{entry['id']} {row['download_status']} {row.get('detail') or ''}", flush=True)
        write(
            registry,
            records
            + [
                previous.get(
                    item["id"],
                    {
                        **item,
                        "files": [],
                        "bytes": 0,
                        "download_status": "NOT STARTED",
                        "validation_status": "NOT RUN",
                        "downloaded_at": None,
                    },
                )
                for item in entries[len(records) :]
            ],
        )
    write(registry, records)
    write(
        base / "download_status.json",
        [
            {
                field: row.get(field)
                for field in ("id", "key", "download_status", "detail", "bytes", "downloaded_at")
            }
            for row in records
        ],
    )
    return int(failed)
