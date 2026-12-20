import io
import json
import tarfile
from collections import Counter

import numpy as np
import pytest

from ml.decision_models.text_baseline import dataset, route
from ml.preprocessing.audio.quality import canonical_hash, convert, inspect
from ml.preprocessing.text.egyptian import detected_script, normalize
from scripts.common import config
from scripts.mission_asr import segment_bounds, spoken_reference
from scripts.mission_collection import plan_rows
from scripts.mission_download import BudgetedReader, pairs, selected_files
from scripts.mission_overlap import waveform_score
from scripts.mission_preprocess import manifest_row


@pytest.mark.parametrize(
    ("text", "policy", "expected"),
    [
        ("فكّــرني الساعة ٧:٣٠", "asr_train", "فكرني الساعة 7:30"),
        ("ضيف Python lab قبل ۱۲/۰۸", "nlu", "ضيف Python lab قبل 12/08"),
        ("  Call   Ahmed, please! ", "asr_eval", "call ahmed please"),
        ("يَا فكري الساعة ٧", "tts", "يَا فكري الساعة ٧"),
        ("عايز أذاكر ML ٧ ساعات", "asr_eval", "عايز أذاكر ml 7 ساعات"),
    ],
)
def test_normalization(text, policy, expected):
    assert normalize(text, policy) == expected


def test_mixed_script_does_not_claim_spoken_language():
    assert detected_script("ضيف Python lab") == "arabic_latin"
    assert detected_script("fakarny sa3a 7") == "latin"


def test_non_speech_annotations_do_not_become_english_references():
    assert spoken_reference("[Music]") == ""
    assert spoken_reference("[laughs] الساعة ٧:٣٠") == "الساعة 7:30"


def test_webdataset_decimal_timestamp_strings_are_seconds():
    assert segment_bounds({"begin_time": "6.580", "end_time": "8.782"}, 16000) == (
        6.58,
        8.782,
        105280,
        140512,
    )


def test_silence_and_canonical_audio():
    settings = config("training")["audio"]
    signal = np.zeros((8000, 2), dtype="float32")
    mono, info = inspect(signal, 8000, settings)
    assert info["quality_flags"] == ["insufficient_active_audio"]
    pcm = convert(mono, 8000)
    assert pcm.dtype.itemsize == 2 and len(pcm) == 16000
    assert canonical_hash(pcm) == canonical_hash(np.zeros(16000, dtype="<i2"))


def test_tar_pairs_and_budget():
    output = io.BytesIO()
    with tarfile.open(fileobj=output, mode="w") as archive:
        for name, data in [("record.wav", b"wave bytes"), ("record.json", b'{"dialect":"EGY"}')]:
            member = tarfile.TarInfo(name)
            member.size = len(data)
            archive.addfile(member, io.BytesIO(data))
    buffer = BudgetedReader(io.BytesIO(output.getvalue()), [10240])
    with tarfile.open(fileobj=buffer, mode="r|*") as archive:
        [(name, wav, metadata)] = pairs(archive)
    assert (name, wav, json.loads(metadata)["dialect"]) == ("record", b"wave bytes", "EGY")
    limited = BudgetedReader(io.BytesIO(b"stream"), [1])
    assert limited.read(2) == b"s"
    with pytest.raises(OSError):
        limited.read(1)


def test_waveform_overlap_detects_small_shift_but_not_independent_signal():
    rng = np.random.default_rng(12)
    source = rng.standard_normal(4000)
    shifted = np.concatenate([np.zeros(40), source[:-40]]) * 0.6
    assert waveform_score(source, shifted, 80) > 0.95
    assert waveform_score(source, rng.standard_normal(4000), 80) < 0.15


def test_scope_and_pinning():
    entry = {"prefix": "EGY/train/", "revision": "pinned"}
    files = [{"path": "EGY/train/001.tar"}, {"path": "SYR/train/001.tar"}]
    assert selected_files(entry, {"revision": "pinned", "files": files}) == files[:1]
    with pytest.raises(ValueError):
        selected_files(entry, {"revision": "new", "files": files})


def test_manifest_preserves_missing_speaker_and_original_text():
    row = manifest_row(
        {"key": "fixture", "allowed_use": "evaluation_only"}, "id", transcript="ساعة ٧"
    )
    assert row["speaker_id"] is None and row["gender"] is None
    assert row["text_original"] == "ساعة ٧" and row["text_normalized"] == "ساعة 7"


def test_split_and_collection_counts():
    partitions = dataset(42)
    groups = {split: {row["group_id"] for row in rows} for split, rows in partitions.items()}
    assert len(set.union(*groups.values())) == sum(map(len, groups.values()))
    prompts = list(plan_rows(42))
    assert Counter(row["planned_split"] for row in prompts) == {
        "train": 8000,
        "validation": 1000,
        "test": 1000,
    }
    assert Counter(row["label"] for row in prompts) == {
        "egyptian_arabic": 4000,
        "arabic_english_mixed": 2000,
        "english": 1000,
        "wake_word": 2000,
        "negative": 1000,
    }
    assert set(Counter(row["speaker_slot"] for row in prompts).values()) == {100}


def test_decision_requests_clarification_and_keeps_confirmation():
    assert route("فكرني بكرة", "set_reminder", 0.95, 0.7)["selected_model"] == "clarification"
    assert route("list my tasks", "list_tasks", 0.4, 0.7)["selected_model"] == "clarification"
    assert route("list my tasks", "list_tasks", 0.95, 0.7)["selected_model"] == "deterministic"
    assert route("send it", "request_send_email", 0.95, 0.7)["confirmation_required"]
