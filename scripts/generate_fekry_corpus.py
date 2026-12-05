"""Build reproducible FEKRY text fixtures and a consented recording collection plan."""

import json
import re
from datetime import date, timedelta
from string import Formatter

from scripts.common import ROOT, read

CUSTOM = ROOT / "data/custom"
TEMPLATES = read(CUSTOM / "command_templates.json")
VALUES = read(CUSTOM / "command_values.json")
REQUIREMENTS = read(ROOT / "contracts/action_requirements.json")
REFERENCE = "2026-12-05T13:00:00+02:00"
FORM_NAMES = {
    "ar": "egyptian_arabic",
    "en": "english",
    "mix": "arabic_english_mixed",
    "az": "arabizi",
}
COUNTS = {"ar": 6, "en": 4, "mix": 5, "az": 5}
PAIRED_PREFIXES = (
    ("", ""),
    ("لو سمحت، ", "law sama7t, "),
    ("معلش، ", "ma3lesh, "),
    ("يا فكري، ", "ya fekry, "),
    ("ممكن ", "momken "),
    ("طيب، ", "tayeb, "),
    ("بعد إذنك، ", "ba3d eznak, "),
    ("يا فكري لو سمحت، ", "ya fekry law sama7t, "),
    ("بس من فضلك، ", "bas men fadlak, "),
)
EN_PREFIXES = ("", "Please ", "FEKRY, ", "One thing: ")
MIX_PREFIXES = ("", "لو سمحت، ", "يا فكري، ", "طيب، ", "بعد إذنك، ")
VALUE_FIELDS = {
    "task_title": "activity",
    "task_ref": "activity",
    "reminder_ref": "activity",
    "event_title": "activity",
    "event_ref": "activity",
    "email_ref": "activity",
    "email_subject": "activity",
    "email_body": "activity",
    "plan_ref": "subject",
    "subject": "subject",
    "availability_period": "period",
    "preference_key": "preference",
    "preference_value": "value",
    "account_type": "provider",
    "memory_reason": "privacy",
    "topic": "unsupported",
}
REFERENCE_FIELDS = {"task_ref", "reminder_ref", "event_ref", "plan_ref", "email_ref"}
PROTECTED = ("Python", "Gmail", "Google Calendar", "Bluetooth")
RENDER = Formatter()


def fields(name, scenario):
    """Return surface forms and a language-independent slot value."""
    if name == "date_expression":
        value = date(2026, 12, 6) + timedelta(days=scenario)
        day = value.day
        return (f"يوم {day} ديسمبر", f"December {day}", f"yom {day} December"), value.isoformat()
    if name == "time_expression":
        value = f"{8 + scenario:02d}:{30 if scenario % 2 else 0:02d}"
        return (value,) * 3, value
    if name == "recipient_email":
        value = f"course-team-{scenario + 1:02d}@example.test"
        return (value,) * 3, value
    values = VALUES[VALUE_FIELDS[name]][scenario]
    if name == "email_body":
        ar, en, az = values
        return (
            f"ممكن نأكد تفاصيل {ar}؟",
            f"Could we confirm the details for {en}?",
            f"momken ne2aked tafaseel {az}?",
        ), f"Could we confirm the details for {en}?"
    return values, values[1]


def render(intent, scenario, form, variant):
    template = TEMPLATES[intent][form][variant % 2]
    if form == "en":
        text = EN_PREFIXES[variant]
    elif form == "mix":
        text = MIX_PREFIXES[variant]
    else:
        text = PAIRED_PREFIXES[variant][form == "az"]

    spans = []
    resolved = {}
    for literal, name, _, _ in RENDER.parse(template):
        text += literal
        if name is None:
            continue
        values, normalized = fields(name, scenario)
        if form == "en" or (form == "mix" and name == "subject"):
            value = values[1]
        elif form == "az":
            value = values[2]
        else:
            value = values[0]
        entity = "reference" if name in REFERENCE_FIELDS else name
        if entity != "memory_reason":
            start = len(text)
            spans.append({"type": entity, "start": start, "end": start + len(value), "text": value})
            resolved[entity] = normalized
        text += value
    if form == "en" and text.startswith("Please "):
        text = text[:7] + text[7].lower() + text[8:]
    return text, spans, resolved


def provenance(identifier, group):
    return {
        "id": identifier,
        "group_id": group,
        "source": "illustrative_synthetic",
        "review_status": "pending_human_review",
        "split": "unassigned",
    }


def group_id(intent, scenario):
    return f"FEKRY-{intent.replace('_', '-').upper()}-{scenario + 1:02d}"


def record(intent, scenario, form, variant):
    text, spans, slots = render(intent, scenario, form, variant)
    rule = REQUIREMENTS.get(intent, {})
    missing = [field for field in rule.get("required_fields", []) if field not in slots]
    group = group_id(intent, scenario)
    return {
        **provenance(f"SYN-CMD-{group}-{form}-{variant + 1}", group),
        "text": text,
        "normalized_text": render(intent, scenario, "ar", variant)[0] if form == "az" else text,
        "language_form": FORM_NAMES[form],
        "intents": [intent],
        "dialogue_act": "new_request",
        "entities": spans,
        "resolved_slots": slots,
        "reference_datetime": REFERENCE,
        "timezone": "Africa/Cairo",
        "missing_fields": missing,
        "ambiguous_fields": [],
        "expected_decision": "reject_unsupported"
        if intent == "unsupported_request"
        else "ask_clarification"
        if missing
        else "accept_result",
        "confirmation_required": rule.get("confirmation_required", False),
    }


def arabizi_pair(intent, scenario, variant, command=None):
    text = command["text"] if command else render(intent, scenario, "az", variant)[0]
    arabic = render(intent, scenario, "ar", variant)[0]
    numbers = re.findall(r"(?<!\w)\d+(?!\w)", text)
    return {
        **provenance(
            f"SYN-PAIR-{group_id(intent, scenario)}-{variant + 1}", group_id(intent, scenario)
        ),
        "text": text,
        "normalized_text": arabic,
        "protected_english_terms": [term for term in PROTECTED if term in text and term in arabic],
        "numeric_values": list(map(int, numbers)),
        "linked_command_id": command["id"] if command else None,
    }


def text_corpus(groups):
    commands = []
    pairs = []
    for index, (intent, scenario) in enumerate(groups):
        for form, count in COUNTS.items():
            for variant in range(count):
                command = record(intent, scenario, form, variant)
                commands.append(command)
                if form == "az":
                    pairs.append(arabizi_pair(intent, scenario, variant, command))
        for variant in range(5, 9 if index % 3 == 0 else 8):
            pairs.append(arabizi_pair(intent, scenario, variant))
    return commands, pairs


def turn(
    speaker, text, intent, act, state, decision="accept_result", revision=None, approval=False
):
    return {
        "speaker": speaker,
        "text": text,
        "intents": [intent] if intent else [],
        "dialogue_act": act,
        "expected_decision": decision,
        "state_after": state,
        "pending_action_revision": revision,
        "approval_required": approval,
    }


def dialogues():
    cases = (
        "set_reminder",
        "reschedule_event",
        "request_send_email",
        "update_task",
        "disable_memory",
    )
    for index in range(500):
        intent = cases[index % len(cases)]
        scenario, variation = divmod(index // len(cases), 8)
        language = "en" if variation % 4 == 1 else "ar"
        en = language == "en"
        group = group_id(intent, scenario)
        form = ("ar", "en", "mix", "az")[variation % 4]
        opened = render(intent, scenario, form, variation // 4)[0]
        initial = {"mock_scenario": True}
        pending = {"pending_intent": intent}
        if intent == "set_reminder":
            title = fields("task_title", scenario)[0]
            day = fields("date_expression", scenario)[0]
            if form == "az":
                opened = f"fakarny be {title[2]} {day[2]}"
            elif form == "mix":
                opened = f"اعملي reminder لـ{title[0]} {day[0]}"
            else:
                opened = (
                    f"Remind me about {title[1]} on {day[1]}"
                    if en
                    else f"فكرني بـ{title[0]} {day[0]}"
                )
            prefix = EN_PREFIXES[variation % 4] if en else PAIRED_PREFIXES[variation][form == "az"]
            opened = prefix + opened
            time = f"{9 + variation:02d}:30"
            waiting = {**pending, "missing_fields": ["time_expression"]}
            turns = [
                turn("user", opened, intent, "new_request", waiting, "ask_clarification", 1),
                turn(
                    "assistant",
                    "What time?" if en else "الساعة كام؟",
                    None,
                    "provide_information",
                    waiting,
                    "ask_clarification",
                    1,
                ),
                turn(
                    "user",
                    time if en else f"الساعة {time}",
                    intent,
                    "provide_information",
                    {**pending, "time_expression": time},
                    revision=2,
                ),
            ]
            outcome = "Reminder fields completed"
        elif intent == "reschedule_event":
            moved_time = f"{10 + variation:02d}:15"
            turns = [
                turn("user", opened, intent, "new_request", pending, revision=1, approval=True),
                turn(
                    "assistant",
                    "Please review the proposed time."
                    if en
                    else "راجع الميعاد المقترح قبل التأكيد.",
                    None,
                    "provide_information",
                    pending,
                    revision=1,
                    approval=True,
                ),
                turn(
                    "user",
                    f"Actually at {moved_time}." if en else f"لا، خليها الساعة {moved_time}.",
                    intent,
                    "correct_information",
                    {**pending, "time_expression": moved_time},
                    revision=2,
                    approval=True,
                ),
            ]
            outcome = "Revised proposal awaits fresh confirmation"
        elif intent == "request_send_email":
            turns = [
                turn("user", opened, intent, "new_request", pending, revision=1, approval=True),
                turn(
                    "assistant",
                    "Please review the draft before sending."
                    if en
                    else "راجع المسودة الأول قبل الإرسال.",
                    None,
                    "provide_information",
                    pending,
                    revision=1,
                    approval=True,
                ),
                turn(
                    "user",
                    "Cancel it." if en else "ألغي الإرسال.",
                    intent,
                    "cancel",
                    {"cancelled": True},
                ),
            ]
            outcome = "Pending email cancelled"
        elif intent == "update_task":
            initial["candidate_tasks"] = ["original", "copy"]
            ambiguous = {**pending, "ambiguous_fields": ["reference"]}
            selected = "original" if variation % 2 else "copy"
            clarification = {
                "original": {"en": "The original one.", "ar": "قصدي المهمة الأصلية."},
                "copy": {"en": "The copy.", "ar": "قصدي النسخة التانية."},
            }
            turns = [
                turn("user", opened, intent, "new_request", ambiguous, "ask_clarification", 1),
                turn(
                    "assistant",
                    "Original or copy?" if en else "تقصد المهمة الأصلية ولا النسخة؟",
                    None,
                    "provide_information",
                    ambiguous,
                    "ask_clarification",
                    1,
                ),
                turn(
                    "user",
                    clarification[selected][language],
                    intent,
                    "provide_information",
                    {**pending, "reference": selected},
                    revision=2,
                ),
            ]
            outcome = "Task reference disambiguated"
        else:
            turns = [
                turn("user", opened, intent, "new_request", pending, revision=1, approval=True),
                turn(
                    "assistant",
                    "Confirm turning off memory?" if en else "متأكد إنك عايز تقفل الذاكرة؟",
                    None,
                    "provide_information",
                    pending,
                    revision=1,
                    approval=True,
                ),
                turn(
                    "user",
                    "Yes, turn it off." if en else "أيوه، اقفلها.",
                    intent,
                    "confirm",
                    {"confirmation_intent_detected": True},
                    revision=1,
                    approval=True,
                ),
            ]
            outcome = "Confirmation recognized for the current pending revision"
        yield {
            **provenance(f"SYN-DLG-{index + 1:04d}", group),
            "initial_state": initial,
            "turns": turns,
            "expected_final_outcome": outcome,
        }


def recording_prompts(groups):
    """Assign disjoint scenario groups to 30 placeholder speaker slots."""
    formats = (
        [("ar", i) for i in range(4)]
        + [("mix", i) for i in range(4)]
        + [("en", i) for i in range(2)]
    )
    session_intents = [name for name in TEMPLATES if name != "unsupported_request"]
    ordered = [(name, index) for index in range(14) for name in session_intents]
    assert set(ordered) <= set(groups)
    for slot in range(30):
        collection_split = "train" if slot < 21 else "validation" if slot < 26 else "test"
        for intent, scenario in ordered[slot * 6 : (slot + 1) * 6]:
            for form, variant in formats:
                command = record(intent, scenario, form, variant)
                yield {
                    "id": f"PROMPT-{command['id']}",
                    "group_id": command["group_id"],
                    "speaker_slot": f"SLOT-{slot + 1:02d}",
                    "collection_split": collection_split,
                    "collection_status": "pending_recording",
                    "linked_command_id": command["id"],
                    "spoken_form": FORM_NAMES[form],
                    "prompt": command["text"],
                    "egyptian_arabic_reference": render(intent, scenario, "ar", variant)[0],
                    "english_reference": render(intent, scenario, "en", variant)[0],
                }


def write_jsonl(path, rows):
    with path.open("w", encoding="utf-8", newline="\n") as output:
        for row in rows:
            output.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n")


def main():
    groups = [
        (intent, index)
        for intent in TEMPLATES
        for index in range(20 if intent == "unsupported_request" else 14)
    ]
    commands, pairs = text_corpus(groups)
    for form in COUNTS:
        write_jsonl(
            CUSTOM / "commands" / f"synthetic-{form}.jsonl",
            (row for row in commands if row["language_form"] == FORM_NAMES[form]),
        )
    write_jsonl(CUSTOM / "arabizi/synthetic.jsonl", pairs)
    write_jsonl(CUSTOM / "dialogue/synthetic.jsonl", dialogues())
    write_jsonl(CUSTOM / "speech/recording_prompts.jsonl", recording_prompts(groups))


if __name__ == "__main__":
    main()
