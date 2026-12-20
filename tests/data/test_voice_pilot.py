import shutil
import subprocess

import pytest

from scripts import voice_pilot
from scripts.voice_pilot import (
    CATEGORIES,
    convert,
    file_hash,
    gather,
    natural,
    route_prediction,
    wav_pcm,
)


@pytest.fixture
def ffmpeg_tools():
    ffmpeg, ffprobe = shutil.which("ffmpeg"), shutil.which("ffprobe")
    if not ffmpeg or not ffprobe:
        pytest.skip("FFmpeg and FFprobe are required for audio integration tests")
    return ffmpeg, ffprobe


def test_natural_recording_order(tmp_path):
    paths = [tmp_path / f"Recording {index}.mp4" for index in (9, 20, 1, 10)]
    assert [path.name for path in sorted(paths, key=natural)] == [
        "Recording 1.mp4",
        "Recording 9.mp4",
        "Recording 10.mp4",
        "Recording 20.mp4",
    ]


def test_routing_uses_confidence_and_simulation():
    class Classifier:
        classes_ = ("list_tasks", "create_event")

        def predict_proba(self, inputs):
            assert inputs == ["ضيف الاجتماع بكرة"]
            return [[0.1, 0.9]]

    result = route_prediction(Classifier(), 0.8, "ضيف الاجتماع بكرة")
    assert result["intent"] == "create_event"
    assert result["selected_model"] == "clarification"
    assert result["confirmation_required"]
    assert result["execution"] == "simulation_only"


def test_mp4_conversion_and_duplicate_mapping(tmp_path, ffmpeg_tools):
    ffmpeg, _ffprobe = ffmpeg_tools
    speaker = "Speaker_001"
    for category in CATEGORIES:
        (tmp_path / speaker / category).mkdir(parents=True)
    directory = tmp_path / speaker / "ASR"
    original = directory / "Recording 2.mp4"
    subprocess.run(
        [
            ffmpeg,
            "-v",
            "error",
            "-f",
            "lavfi",
            "-i",
            "sine=frequency=440",
            "-t",
            "0.5",
            "-c:a",
            "aac",
            str(original),
        ],
        check=True,
    )
    shutil.copyfile(original, directory / "Recording 10.mp4")
    (directory / "Recording 11.mp4").write_bytes(b"invalid container")
    before = file_hash(original)
    rows = gather(tmp_path, speaker, *ffmpeg_tools)
    assert [row["recording_id"] for row in rows] == [
        "SPK001_ASR_001",
        "SPK001_ASR_002",
        "SPK001_ASR_003",
    ]
    assert rows[1]["duplicate_of"] == rows[0]["recording_id"]
    assert rows[2]["quality_status"] == "REJECTED"
    assert rows[0]["actual_transcript"] is None and rows[0]["expected_transcript"] is None
    assert rows[0]["original_sample_rate"] == 44100
    assert len(wav_pcm(tmp_path / rows[0]["processed_path"])) >= 7900
    assert file_hash(original) == before
    source, pcm = convert(original, tmp_path / rows[0]["processed_path"], *ffmpeg_tools)
    assert source["codec_name"] == "aac" and pcm.size


def test_metadata_workbook_preserves_other_speakers(tmp_path, monkeypatch):
    from openpyxl import Workbook, load_workbook

    for folder in ("metadata", "reports"):
        (tmp_path / folder).mkdir()
    workbook = Workbook()
    workbook.active.title = "Speaker_002"
    workbook.active["A1"] = "existing value"
    workbook.save(tmp_path / "FEKRY_Voice_Metadata.xlsx")
    monkeypatch.setattr(voice_pilot, "dashboard", lambda *args: None)
    row = {
        "recording_id": "SPK001_ASR_001",
        "original_filename": "recording.mp4",
        "original_path": "Speaker_001/ASR/recording.mp4",
        "file_hash": "test",
        "recording_type": "ASR",
        "processed_path": None,
        "sequence_number": 1,
        "mapping_confidence": "filename_order_only",
        "processed_hash": None,
        "predictions": {},
        "actual_transcript": None,
        "wake_word_label": None,
        "review_status": "PENDING",
        "transcript_review_status": "UNVERIFIED",
        "quality_status": "REJECTED",
        "duplicate_of": None,
        "routing": {},
    }
    result = voice_pilot.export(tmp_path, "Speaker_001", [row])
    copied = load_workbook(tmp_path / "metadata/FEKRY_Voice_Metadata.xlsx")
    assert copied["Speaker_002"]["A1"].value == "existing value"
    assert copied["Speaker_001"]["A2"].value == row["recording_id"]
    assert result["verified_transcripts"] == 0
