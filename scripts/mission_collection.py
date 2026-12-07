"""Generate the 100-speaker collection plan and validate recorded batches locally."""

import json
from collections import Counter, defaultdict
from itertools import cycle

import soundfile as sf

from ml.preprocessing.splits import group_splits
from scripts.acquisition import safe_path, sha256
from scripts.common import ROOT
from scripts.mission_preprocess import json_lines

COMMANDS = ROOT / "data/custom/commands"
COLLECTION = ROOT / "private/mission-collection"
NEGATIVE = (
    "يا فخري",
    "يا فكرتي",
    "يا فكريه",
    "فكرت في الموضوع",
    "إنت فاكر الميعاد؟",
    "ممكن تقولي الساعة كام؟",
    "أنا مستني عند الباب",
    "الملف لسه مفتوح",
    "اقرأ كلام طبيعي من غير عبارة التنبيه",
    "سجّل صوت المكان بس",
)
CONDITIONS = (
    "quiet close microphone",
    "quiet at 2 meters",
    "ordinary room background",
    "natural fast speech",
)


def plan_rows(seed):
    commands = [
        row
        for form in ("ar", "mix", "en")
        for row in json_lines(COMMANDS / f"synthetic-{form}.jsonl")
    ]
    groups = defaultdict(set)
    for row in commands:
        groups[row["intents"][0]].add(row["group_id"])
    assignments = group_splits(groups, seed)
    prompts = defaultdict(list)
    for row in commands:
        prompts[assignments[row["group_id"]], row["language_form"]].append(row)
    pools = {key: cycle(value) for key, value in prompts.items()}
    for number in range(1, 101):
        slot = f"FEKRY-V2-{number:03d}"
        split = "train" if number <= 80 else "validation" if number <= 90 else "test"
        entries = []
        for form, count in (("egyptian_arabic", 40), ("arabic_english_mixed", 20), ("english", 10)):
            for _ in range(count):
                row = next(pools[split, form])
                entries.append((form, row["text"], row["group_id"], row["id"]))
        entries.extend(("wake_word", "يا فكري", None, None) for _ in range(20))
        entries.extend(("negative", phrase, None, None) for phrase in NEGATIVE)
        for index, (label, text, group, linked) in enumerate(entries, 1):
            yield {
                "prompt_id": f"{slot}-{index:03d}",
                "speaker_slot": slot,
                "planned_split": split,
                "collection_status": "prompt_pending_review",
                "label": label,
                "prompt": text,
                "scenario_group": group,
                "linked_command_id": linked,
                "requested_condition": CONDITIONS[(number + index) % len(CONDITIONS)],
            }


def create_plan(seed):
    COLLECTION.mkdir(parents=True, exist_ok=True)
    target = COLLECTION / f"prompt-plan-{seed}.jsonl"
    with target.open("w", encoding="utf-8") as stream:
        for prompt in plan_rows(seed):
            stream.write(json.dumps(prompt, ensure_ascii=False) + "\n")
    return target


def validate_batch(batch, seed):
    """Report counts from a private annotation ledger without exposing participant IDs."""
    prompts = {row["prompt_id"]: row for row in plan_rows(seed)}
    speakers, slots, sessions = {}, {}, {}
    seen, hashes = set(), set()
    counts = Counter()
    duration = 0.0
    for row in json_lines(batch):
        prompt = prompts[row["prompt_id"]]
        speaker, session = row["speaker_id"], row["session_id"]
        slot, split = prompt["speaker_slot"], prompt["planned_split"]
        if not all(
            isinstance(row.get(name), str) and row[name].strip()
            for name in ("speaker_id", "session_id", "consent_ref")
        ):
            raise ValueError(
                "The private ledger must record speaker, session and a consent reference"
            )
        if speakers.setdefault(speaker, slot) != slot or slots.setdefault(slot, speaker) != speaker:
            raise ValueError("Speaker and allocated slot must be one-to-one")
        if sessions.setdefault(session, (speaker, split)) != (speaker, split):
            raise ValueError("Session must stay with one speaker and split")
        if row["prompt_id"] in seen:
            raise ValueError("Duplicate recorded prompt")
        seen.add(row["prompt_id"])
        path = safe_path(batch.parent, row["audio_path"])
        if path.suffix.lower() != ".wav" or not path.is_file():
            raise ValueError("Recording ledger must point to a local WAV")
        digest = sha256(path)
        if digest in hashes:
            raise ValueError("Duplicate recording bytes across prompt IDs")
        hashes.add(digest)
        info = sf.info(path)
        if (info.samplerate, info.channels, info.subtype) != (
            16000,
            1,
            "PCM_16",
        ) or info.duration <= 0:
            raise ValueError("Expected non-empty 16 kHz mono PCM16 WAV")
        if prompt["label"] != "negative" and not str(row.get("text_original") or "").strip():
            raise ValueError("Record the actual spoken transcript in the private ledger")
        counts[prompt["label"]] += 1
        duration += info.duration
    return {
        "recordings": sum(counts.values()),
        "by_label": dict(counts),
        "hours": duration / 3600,
        "participants": len(speakers),
        "consent_verification": "Reference presence only; collection team retains consent evidence",
    }
