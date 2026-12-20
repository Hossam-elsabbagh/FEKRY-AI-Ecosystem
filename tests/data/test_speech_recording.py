import json

import pytest

from scripts.record_fekry_speech import (
    RATE,
    bind_slot,
    export_manifest,
    load_prompts,
    save_take,
    take_path,
)


def test_recording_links_prompt_and_actual_transcript(tmp_path):
    prompts = load_prompts()
    first = next(iter(prompts.values()))
    slot = first["speaker_slot"]
    participant = bind_slot(tmp_path, slot, "SPK-01", "CONSENT-01")
    assert bind_slot(tmp_path, slot) == participant
    transcript = "ضيف مهمة مراجعة مادة الجبر"
    # A fixed PCM fixture exercises storage without a microphone or participant.
    pcm = b"\x00\x02" * RATE
    saved = save_take(tmp_path, first, participant, "SESSION-01", pcm, transcript)
    manifest, rows = export_manifest(tmp_path, prompts)
    assert rows == [saved]
    assert saved["transcript"] == transcript
    assert saved["conditions"]["prompt_text"] == first["prompt"]
    assert saved["conditions"]["linked_command_id"] == first["linked_command_id"]
    assert saved["split"] == first["collection_split"]
    assert saved["duration_seconds"] == 1
    assert (manifest.parent / saved["audio_path"]).is_file()
    assert json.loads(manifest.read_text(encoding="utf-8")) == saved
    with pytest.raises(ValueError, match="already has a saved take"):
        save_take(tmp_path, first, participant, "SESSION-02", pcm, transcript)

    audio = take_path(tmp_path, first) / "audio.wav"
    contents = bytearray(audio.read_bytes())
    contents[-1] ^= 1
    audio.write_bytes(contents)
    with pytest.raises(ValueError, match="checksum mismatch"):
        export_manifest(tmp_path, prompts)
    assert json.loads(manifest.read_text(encoding="utf-8")) == saved


def test_speaker_assignment_cannot_cross_slots(tmp_path):
    with pytest.raises(ValueError, match="after obtaining consent"):
        bind_slot(tmp_path, "SLOT-01", "SPK-01")
    bind_slot(tmp_path, "SLOT-01", "SPK-01", "CONSENT-01")
    with pytest.raises(ValueError, match="already assigned"):
        bind_slot(tmp_path, "SLOT-22", "spk-01", "CONSENT-01")
    with pytest.raises(ValueError, match="already belongs"):
        bind_slot(tmp_path, "SLOT-01", "SPK-02", "CONSENT-02")
