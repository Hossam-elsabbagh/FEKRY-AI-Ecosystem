"""Generate and export FEKRY's versioned synthetic intent/routing benchmark."""

import argparse
import csv
import hashlib
import html
import json
import random
import re
from collections import Counter, defaultdict
from datetime import date, timedelta
from pathlib import Path
from string import Formatter
from tempfile import TemporaryDirectory

import pyarrow as pa
import pyarrow.parquet as pq
from jsonschema import Draft202012Validator

from ml.decision_models.model_router import preferences
from ml.preprocessing.text.egyptian import detected_script, normalize
from scripts.common import ROOT, read, write

SOURCE = ROOT / "data/custom/intent_routing"
DEFAULT = ROOT / "data/processed/intent_routing_v1"
FORMS = {
    "ar": ("egyptian_arabic", 40, "arabic", 0),
    "mix": ("arabic_english_mixed", 30, "arabic_latin", 0),
    "az": ("arabizi", 20, "latin", 2),
    "en": ("english", 10, "latin", 1),
}
SPLITS = {"train": 21000, "validation": 4500, "test": 4500}
COMPLEXITY = {"simple": 18000, "moderate": 7500, "complex": 4500}
MONTHS = (
    ("يناير", "January", "yanayer"),
    ("فبراير", "February", "fabrayer"),
    ("مارس", "March", "mares"),
    ("أبريل", "April", "abreel"),
    ("مايو", "May", "mayo"),
    ("يونيو", "June", "yonyo"),
    ("يوليو", "July", "yolyo"),
    ("أغسطس", "August", "aghostos"),
    ("سبتمبر", "September", "september"),
    ("أكتوبر", "October", "october"),
    ("نوفمبر", "November", "november"),
    ("ديسمبر", "December", "december"),
)
VOCAB = {
    "media": [
        ("حكايات البحر", "Sea Stories", "7ekayat el ba7r"),
        ("ليالي القاهرة", "Cairo Nights", "layaly el 2ahera"),
        ("نص الطريق", "Halfway There", "nos el taree2"),
        ("أول الصيف", "Early Summer", "awel el seif"),
        ("بين الشوارع", "Between Streets", "bein el shaware3"),
        ("ضوء الصبح", "Morning Light", "daw el sob7"),
        ("موعد القطر", "Train Time", "maw3ed el 2atr"),
        ("بعد المطر", "After the Rain", "ba3d el matar"),
    ],
    "person": [
        ("أحمد", "Ahmed", "A7mad"),
        ("منى", "Mona", "Mona"),
        ("سارة", "Sara", "Sara"),
        ("عمر", "Omar", "3omar"),
        ("هنا", "Hana", "Hana"),
        ("مروان", "Marwan", "Marwan"),
        ("نور", "Nour", "Nour"),
        ("مريم", "Mariam", "Maryam"),
    ],
    "city": [
        ("القاهرة", "Cairo", "el 2ahera"),
        ("أسوان", "Aswan", "Aswan"),
        ("طنطا", "Tanta", "Tanta"),
        ("الفيوم", "Faiyum", "el fayoum"),
        ("دمياط", "Damietta", "Domyat"),
        ("بورسعيد", "Port Said", "Bor Sa3eed"),
        ("المنصورة", "Mansoura", "el mansoura"),
        ("السويس", "Suez", "el sewes"),
    ],
    "app": [
        ("برنامج الفيديوهات", "the video player", "bernameg el video"),
        ("مسجل الصوت", "the recorder", "mosagel el soot"),
        ("تطبيق الاجتماعات", "the meetings app", "tatbee2 el egtema3at"),
        ("مشغل الأغاني", "the music player", "moshaghel el aghany"),
        ("تطبيق المكالمات", "the calling app", "tatbee2 el mokalmat"),
        ("برنامج البودكاست", "the podcast app", "bernameg el podcast"),
        ("قارئ الكتب", "the book reader", "2are2 el kotob"),
        ("تطبيق الدروس", "the lessons app", "tatbee2 el doroos"),
    ],
}
ADDED = {
    "ar": (
        " وبعدها فكرني بنفس الموضوع",
        " ولو التفاصيل مش كفاية اسألني الأول",
        "غير ميعاد تذكير {item} من فضلك",
        "حاضر، تحب أنقله لإمتى؟",
    ),
    "mix": (
        " وبعدها اعمل reminder لنفس الموضوع",
        " ولو في details ناقصة اسألني الأول",
        "غير ميعاد الreminder بتاع {item}",
        "تمام، أخليه إمتى؟",
    ),
    "az": (
        " w ba3deha fakarny benafs el mawdoo3",
        " w law el tafaseel mesh kefaya es2alny el awel",
        "ghayar me3ad tazkeer {item} men fadlak",
        "7ader, te7eb an2olo lemta",
    ),
    "en": (
        " and then remind me about the same thing",
        " and ask me first if you need any details",
        "Change the date of my reminder for {item}",
        "Sure, when should I move it to?",
    ),
}
COMBINE = {"email", "reminders", "calendar", "tasks", "study"}
SEED_INTENTS = {
    "email": ("draft_email", "request_send_email"),
    "reminders": ("set_reminder",),
    "calendar": ("check_availability", "create_event"),
    "tasks": ("create_task", "list_tasks", "complete_task"),
    "study": ("generate_study_plan",),
    "memory": ("save_preference", "get_preferences", "disable_memory"),
}


def pipe_rows(path):
    return [
        line.split("|")
        for line in path.read_text(encoding="utf-8-sig").splitlines()
        if line and not line.startswith("#")
    ]


def dataset_inputs():
    features = {
        key: {
            "quota": int(quota),
            "intent": intent,
            "support_status": status,
            "tool": tool,
            "vocabulary": vocabulary,
        }
        for key, quota, intent, status, tool, vocabulary in pipe_rows(SOURCE / "features.psv")
    }
    templates = {
        (key, form): variants for key, form, *variants in pipe_rows(SOURCE / "scenarios.psv")
    }
    return features, templates


def allocate(features):
    limits = {key: total // 100 for key, total in SPLITS.items()}
    blocks = {key: feature["quota"] // 100 for key, feature in features.items()}
    result = {key: {split: 0 for split in limits} for key in features}
    for split in ("validation", "test"):
        for _ in range(limits[split]):
            key = max(blocks, key=lambda key: blocks[key] * 0.15 - result[key][split])
            result[key][split] += 1
    for key in features:
        result[key]["train"] = blocks[key] - sum(result[key].values())
    assert all(sum(row[s] for row in result.values()) == n for s, n in limits.items())
    return result


def stable_int(value):
    return int.from_bytes(hashlib.blake2s(value.encode(), digest_size=4).digest(), "big")


def surface_time(index, language, ambiguous):
    if ambiguous:
        hour, minute = divmod(index, 60)
        return f"{hour + 1}:{minute:02d}", {"hour_12": hour + 1, "minute": minute}
    day = date(2027, 1, 1) + timedelta(days=index)
    month = MONTHS[day.month - 1][language]
    return f"{day.day} {month} {day.year}", day.isoformat()


def spans(template, fields):
    text = ""
    entities = []
    for literal, field, _, _ in Formatter().parse(template):
        text += literal
        if field is not None:
            value, canonical, entity_type = fields[field]
            entities.append(
                {
                    "type": entity_type,
                    "text": value,
                    "value": canonical,
                    "start": len(text),
                    "end": len(text) + len(value),
                }
            )
            text += value
    return text, entities


def fingerprint(text):
    return re.sub(r"[^\w]", "", normalize(text, "nlu").casefold())


def make_schedule(features, allocations):
    schedule = [
        (category, split, form)
        for category, split_blocks in allocations.items()
        for split, blocks in split_blocks.items()
        for form, (_, per_block, _, _) in FORMS.items()
        for _ in range(blocks * per_block)
    ]
    rng = random.Random(42)
    complex_ids = {i for i, (key, _, _) in enumerate(schedule) if key == "multi_step"}
    complex_ids.update(
        rng.sample(
            [i for i, (key, _, _) in enumerate(schedule) if key in COMBINE],
            COMPLEXITY["complex"] - len(complex_ids),
        )
    )
    moderate_ids = {i for i, (key, _, _) in enumerate(schedule) if key in {"context", "ambiguous"}}
    moderate_ids.update(
        rng.sample(
            [
                i
                for i, (key, _, _) in enumerate(schedule)
                if i not in complex_ids
                and i not in moderate_ids
                and features[key]["support_status"] != "unsupported"
            ],
            COMPLEXITY["moderate"] - len(moderate_ids),
        )
    )
    return [
        (
            key,
            split,
            form,
            "complex" if i in complex_ids else "moderate" if i in moderate_ids else "simple",
        )
        for i, (key, split, form) in enumerate(schedule)
    ]


def policies(category, feature, complexity, text, clock_time):
    intent = feature["intent"]
    supported = feature["support_status"] != "unsupported"
    compound = complexity == "complex"
    secondary = (
        ["create_task", "set_reminder"]
        if category == "multi_step"
        else ["set_reminder" if intent != "set_reminder" else "create_task"]
        if compound
        else []
    )
    context = category == "context"
    missing = []
    if category == "ambiguous":
        missing = ["date_expression", "time_period"]
    elif not clock_time and (category in {"reminders", "calendar", "multi_step"} or compound):
        missing = ["time_expression"]
    action = (
        "reject_unsupported"
        if not supported
        else "ask_clarification"
        if missing
        else "accept_result"
    )
    confirmation = category == "calendar"
    generation = category in {"email", "conversation", "study"}
    policy_route = preferences(
        {
            "modality": "text",
            "text": text,
            "compound": compound,
            "requires_generation": generation,
            "requires_context": context,
            "pending_action": False,
        }
    )[0]
    route = (
        "unsupported_handler"
        if not supported
        else "clarification_handler"
        if missing
        else "context_resolver"
        if context
        else policy_route
    )
    return {
        "intent": intent,
        "secondary_intents": secondary,
        "route": route,
        "model_route_candidate": policy_route if supported and not missing else None,
        "execution_strategy": "planner"
        if compound and not missing
        else "connector_preview"
        if confirmation
        else route,
        "tool": feature["tool"] if supported else None,
        "tool_candidate": feature["tool"],
        "missing_fields": missing,
        "requires_clarification": bool(missing),
        "requires_context": context,
        "requires_confirmation": confirmation,
        "requires_internet": confirmation,
        "requires_permission": confirmation,
        "required_permissions": ["calendar"] if confirmation else [],
        "requires_llm": supported
        and not missing
        and policy_route in {"small_llm", "advanced_llm", "hybrid_pipeline"},
        "support_status": feature["support_status"],
        "expected_behavior": action,
    }


def seed_rows(category, form, feature, signature_set, attempts):
    requirements = read(ROOT / "contracts/action_requirements.json")
    language, _, script, _ = FORMS[form]
    source = ROOT / f"data/custom/commands/synthetic-{form}.jsonl"
    groups = set()
    for line in source.read_text(encoding="utf-8-sig").splitlines():
        sample = json.loads(line)
        intent = sample["intents"][0]
        key = sample["group_id"]
        text = sample["text"]
        if intent not in SEED_INTENTS[category] or key in groups or detected_script(text) != script:
            continue
        if sample["ambiguous_fields"] or sample["missing_fields"]:
            continue
        signature = fingerprint(text)
        attempts["generated"] += 1
        if signature in signature_set:
            attempts["duplicate_rejections"] += 1
            continue
        signature_set.add(signature)
        groups.add(key)
        policy = requirements[intent]
        permission = policy["permission"]
        generation = intent in {"draft_email", "generate_study_plan"}
        route = preferences(
            {
                "modality": "text",
                "text": text,
                "compound": False,
                "requires_generation": generation,
                "requires_context": False,
                "pending_action": False,
            }
        )[0]
        yield {
            "text": text,
            "normalized_text": normalize(text, "nlu"),
            "language": language,
            "category": category,
            "entities": [
                {**entity, "value": sample["resolved_slots"].get(entity["type"], entity["text"])}
                for entity in sample["entities"]
            ],
            "intent": intent,
            "secondary_intents": [],
            "route": route,
            "model_route_candidate": route,
            "execution_strategy": "connector_preview" if permission else route,
            "tool": feature["tool"],
            "tool_candidate": feature["tool"],
            "missing_fields": [],
            "requires_clarification": False,
            "requires_context": False,
            "requires_confirmation": policy["confirmation_required"],
            "requires_internet": bool(permission),
            "requires_permission": bool(permission),
            "required_permissions": [permission] if permission else [],
            "requires_llm": generation,
            "support_status": feature["support_status"],
            "expected_behavior": "accept_result",
            "complexity": "simple",
            "conversation_history": [],
            "source": "synthetic_fekry_seed",
            "human_reviewed": False,
            "semantic_group_id": f"seed:{key}",
            "template_family_id": f"seed:{intent}",
            "source_template": sample["id"],
            "split": "train",
        }


def generate(features, templates, output):
    vocab = {**read(ROOT / "data/custom/command_values.json"), **VOCAB}
    allocations = allocate(features)
    grouped = Counter(make_schedule(features, allocations))
    seen = set()
    attempts = Counter()
    sequence = 0
    for (category, split, form, complexity), target in grouped.items():
        feature = features[category]
        language, _, script, vocabulary_index = FORMS[form]
        pool = vocab[feature["vocabulary"]]
        split_index = list(SPLITS).index(split)
        template = templates[category, form][split_index]
        extension, moderate, history_user, history_assistant = ADDED[form]
        if complexity == "complex" and category != "multi_step":
            template += (
                extension
                if category != "reminders"
                else {
                    "ar": " وبعدها ضيف نفس الحاجة للمهام",
                    "mix": " وبعدها ضيف نفس الحاجة للtasks",
                    "az": " w ba3deha deef nafs el 7aga lel maham",
                    "en": " and then add it to my task list",
                }[form]
            )
        elif complexity == "moderate" and category not in {"context", "ambiguous"}:
            template += moderate
        rng = random.Random(stable_int(f"{category}:{split}:{form}:{complexity}"))
        candidates = list(range(len(pool) * (720 if category == "ambiguous" else 1200)))
        rng.shuffle(candidates)
        accepted = 0
        if split == "train" and complexity == "simple" and category in SEED_INTENTS:
            for row in seed_rows(category, form, feature, seen, attempts):
                sequence += 1
                attempts["reused_seed_rows"] += 1
                yield {"id": f"FEKRY_{sequence:06d}", **row}
                accepted += 1
                if accepted == target:
                    break
        if accepted == target:
            continue
        for candidate in candidates:
            when_number, item_number = divmod(candidate, len(pool))
            item = pool[item_number]
            item_text = item[vocabulary_index]
            if script == "arabic":
                item_text = re.sub(r"[A-Za-z]+", "تقنية", item_text)
            # Date-only contextual replies must share a split even with different antecedents.
            semantic_key = f"{category}:{when_number}:{0 if category == 'context' else item_number}"
            bucket = stable_int(semantic_key) % 100
            owner = "train" if bucket < 70 else "validation" if bucket < 85 else "test"
            if owner != split:
                continue
            when, canonical_date = surface_time(
                when_number, vocabulary_index, category == "ambiguous"
            )
            has_clock = (
                category in {"reminders", "calendar", "multi_step"} or complexity == "complex"
            ) and stable_int(semantic_key) % 3 == 0
            rendered_template = template
            clock = f"{8 + item_number % 12:02d}:{(when_number % 4) * 15:02d}"
            if has_clock:
                rendered_template = template.replace(
                    "{when}",
                    "{when}"
                    + {
                        "ar": " الساعة ",
                        "mix": " الساعة ",
                        "az": " el sa3a ",
                        "en": " at ",
                    }[form]
                    + "{clock}",
                )
            fields = {
                "clock": (clock, clock, "time_expression"),
                "item": (item_text, item[1], feature["vocabulary"]),
                "when": (
                    when,
                    canonical_date,
                    "time_expression" if category == "ambiguous" else "date_expression",
                ),
            }
            text, entities = spans(rendered_template, fields)
            attempts["generated"] += 1
            if detected_script(text) != script:
                attempts["language_rejections"] += 1
                continue
            signature = fingerprint(text)
            if signature in seen:
                attempts["duplicate_rejections"] += 1
                continue
            seen.add(signature)
            sequence += 1
            yield {
                "id": f"FEKRY_{sequence:06d}",
                "text": text,
                "normalized_text": normalize(text, "nlu"),
                "language": language,
                "category": category,
                "entities": entities,
                **policies(category, feature, complexity, text, has_clock),
                "complexity": complexity,
                "conversation_history": [
                    {"role": "user", "text": history_user.format(item=item_text)},
                    {
                        "role": "assistant",
                        "text": history_assistant
                        if split_index == 0
                        else {
                            "ar": (
                                "طب أنقل التذكير ليوم إيه؟",
                                "التذكير موجود، تحب أغير تاريخه لإيه؟",
                            ),
                            "mix": (
                                "الreminder موجود، إيه الميعاد الجديد؟",
                                "عايز أعمل update للتاريخ لإمتى؟",
                            ),
                            "az": (
                                "tab an2el el tazkeer le yom eh",
                                "el tazkeer mawgood, te7eb aghayar taree5o le eh",
                            ),
                            "en": (
                                "What date should the reminder use now?",
                                "The reminder exists. Which new date should I set?",
                            ),
                        }[form][split_index - 1],
                    },
                ]
                if category == "context"
                else [],
                "source": "synthetic_controlled",
                "human_reviewed": False,
                "semantic_group_id": semantic_key,
                "template_family_id": f"{category}:{split}",
                "source_template": f"{category}:{form}:{split}:{complexity}",
                "split": split,
            }
            accepted += 1
            if accepted == target:
                break
        if accepted < target:
            raise ValueError(
                f"Exhausted {category}/{split}/{form}/{complexity}: {accepted}/{target}"
            )
    write(output / "generation_counts.json", dict(attempts))


def jsonl(path, rows):
    with path.open("w", encoding="utf-8", newline="\n") as stream:
        for row in rows:
            stream.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n")


def schema_for(sample, features):
    def sample_type(value):
        return {str: "string", list: "array", bool: "boolean"}.get(type(value), "null")

    properties = {key: {"type": sample_type(value)} for key, value in sample.items()}
    intents = sorted(
        {feature["intent"] for feature in features.values()}
        | {intent for intents in SEED_INTENTS.values() for intent in intents}
    )
    properties["intent"] = {"enum": intents}
    properties["secondary_intents"]["items"] = {"enum": intents}
    routes = [
        *list(read_routes()),
        "unsupported_handler",
        "clarification_handler",
        "context_resolver",
    ]
    properties["route"] = {"enum": routes}
    properties["model_route_candidate"] = {"enum": [None, *read_routes()]}
    properties["tool"] = {
        "enum": [None, *sorted({feature["tool"] for feature in features.values()})]
    }
    properties["split"] = {"enum": list(SPLITS)}
    properties["complexity"] = {"enum": list(COMPLEXITY)}
    properties["category"] = {"enum": sorted(features)}
    properties["language"] = {"enum": [config[0] for config in FORMS.values()]}
    properties["source"] = {"enum": ["synthetic_controlled", "synthetic_fekry_seed"]}
    properties["human_reviewed"] = {"const": False}
    properties["support_status"] = {
        "enum": ["implemented", "planned", "experimental", "unsupported"]
    }
    properties["id"]["pattern"] = "^FEKRY_[0-9]{6}$"
    properties["entities"]["items"] = {
        "type": "object",
        "required": ["type", "text", "value", "start", "end"],
        "properties": {
            "type": {"type": "string"},
            "text": {"type": "string", "minLength": 1},
            "value": {},
            "start": {"type": "integer", "minimum": 0},
            "end": {"type": "integer", "minimum": 1},
        },
        "additionalProperties": False,
    }
    properties["conversation_history"]["items"] = {
        "type": "object",
        "required": ["role", "text"],
        "properties": {
            "role": {"enum": ["user", "assistant"]},
            "text": {"type": "string", "minLength": 1},
        },
        "additionalProperties": False,
    }
    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "type": "object",
        "required": list(sample),
        "properties": properties,
        "additionalProperties": False,
    }


def read_routes():
    from scripts.common import config

    return config("routing")["route_models"]


def validate(rows, features, schema):
    validation = Draft202012Validator(schema)
    expected_language = {item[0]: item[1] * 300 for item in FORMS.values()}
    assert len(rows) == 30000, len(rows)
    assert Counter(row["language"] for row in rows) == expected_language
    assert Counter(row["category"] for row in rows) == {
        key: feature["quota"] for key, feature in features.items()
    }
    assert Counter(row["split"] for row in rows) == SPLITS
    assert Counter(row["complexity"] for row in rows) == COMPLEXITY
    for key in ("id", "text", "normalized_text"):
        assert len({row[key] for row in rows}) == len(rows), key
    groups = {column: {} for column in ("semantic_group_id", "template_family_id")}
    histories = {}
    language_scripts = {language: script for language, _, script, _ in FORMS.values()}
    for row in rows:
        validation.validate(row)
        assert row["normalized_text"] == normalize(row["text"], "nlu"), row["id"]
        assert detected_script(row["text"]) == language_scripts[row["language"]], row["id"]
        assert row["requires_context"] == bool(row["conversation_history"]), row["id"]
        assert row["requires_clarification"] == bool(row["missing_fields"]), row["id"]
        assert row["requires_permission"] == bool(row["required_permissions"]), row["id"]
        assert row["expected_behavior"] == (
            "reject_unsupported"
            if row["support_status"] == "unsupported"
            else "ask_clarification"
            if row["missing_fields"]
            else "accept_result"
        ), row["id"]
        for entity in row["entities"]:
            assert row["text"][entity["start"] : entity["end"]] == entity["text"], row["id"]
        for column, mapping in groups.items():
            assert mapping.setdefault(row[column], row["split"]) == row["split"], row["id"]
        if row["conversation_history"]:
            history = fingerprint(" ".join(turn["text"] for turn in row["conversation_history"]))
            assert histories.setdefault(history, row["split"]) == row["split"], row["id"]
    return {
        "exact_duplicates": len(rows) - len({row["text"] for row in rows}),
        "normalized_duplicates": len(rows) - len({fingerprint(row["text"]) for row in rows}),
        "semantic_group_split_conflicts": 0,
        "template_family_split_conflicts": 0,
        "conversation_history_split_conflicts": 0,
    }


def near_duplicates(rows):
    """Measure edit-one leakage using deletion keys on normalized character strings."""
    candidates = {}
    matches = set()
    import hashlib

    for row in rows:
        text = fingerprint(row["text"])
        if len(text) < 12:
            continue
        keys = {text, *(text[:index] + text[index + 1 :] for index in range(len(text)))}
        for key in keys:
            digest = hashlib.blake2s(key.encode(), digest_size=12).digest()
            previous = candidates.get(digest)
            if previous is None:
                candidates[digest] = (row["id"], row["split"], text)
            elif previous[1] != row["split"]:
                # A shared deletion key can overmatch two edits. Flag those cases too.
                matches.add((previous[0], row["id"]))
    return sorted(matches)


def to_flat(row, nested):
    return {
        key: (
            json.dumps(value, ensure_ascii=False, separators=(",", ":")) if key in nested else value
        )
        for key, value in row.items()
    }


def export(output, rows, schemas, features, result):
    canonical = output / "fekry_dataset_30000.jsonl"
    jsonl(canonical, rows)
    annotations = output / "annotations"
    write(annotations / "dataset_schema.json", schemas)
    write(annotations / "entity_schema.json", schemas["properties"]["entities"]["items"])
    write(annotations / "feature_registry.json", features)
    write(annotations / "intent_labels.json", schemas["properties"]["intent"]["enum"])
    write(annotations / "route_labels.json", schemas["properties"]["route"]["enum"])
    nested = {key for key, value in rows[0].items() if isinstance(value, (list, dict))}
    flat = [to_flat(row, nested) for row in rows]
    path = output / "fekry_dataset_30000.csv"
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(flat[0]))
        writer.writeheader()
        writer.writerows(flat)
    with path.open(encoding="utf-8-sig", newline="") as stream:
        assert list(csv.DictReader(stream)) == [
            {key: "" if value is None else str(value) for key, value in row.items()} for row in flat
        ]
    parquet = output / "fekry_dataset_30000.parquet"
    pq.write_table(pa.Table.from_pylist(flat), parquet)
    assert pq.read_table(parquet).to_pylist() == flat
    assert [json.loads(line) for line in canonical.read_text(encoding="utf-8").splitlines()] == rows
    views = {
        "intent": ("intent",),
        "route": ("route",),
        "entities": ("entities",),
        "language": ("language",),
        "context": ("conversation_history", "intent", "entities"),
        "multi_intent": ("intent", "secondary_intents"),
        "tool": ("tool", "expected_behavior"),
    }
    for name in ("splits", "views", "human_evaluation", "reports"):
        (output / name).mkdir(exist_ok=True)
    for split in SPLITS:
        jsonl(output / "splits" / f"{split}.jsonl", (row for row in rows if row["split"] == split))
    for name, columns in views.items():
        keys = ("id", "text", "split", *columns)
        jsonl(
            output / "views" / f"{name}.jsonl",
            (
                {key: row[key] for key in keys}
                for row in rows
                if name != "context" or row["requires_context"]
            ),
        )
    arabic = {}
    for row in rows:
        if row["language"] == "egyptian_arabic":
            arabic.setdefault((row["semantic_group_id"], row["complexity"]), row["text"])
    jsonl(
        output / "views" / "arabizi_normalization.jsonl",
        (
            {
                "id": row["id"],
                "text": row["text"],
                "target": target,
                "split": row["split"],
                "target_type": "semantic_paraphrase",
                "human_reviewed": False,
            }
            for row in rows
            if row["language"] == "arabizi"
            if (target := arabic.get((row["semantic_group_id"], row["complexity"])))
        ),
    )
    jsonl(
        output / "views" / "local_llm.jsonl",
        (
            {
                "id": row["id"],
                "split": row["split"],
                "messages": [
                    *row["conversation_history"],
                    {"role": "user", "text": row["text"]},
                    {
                        "role": "assistant",
                        "text": json.dumps(
                            {
                                key: row[key]
                                for key in (
                                    "intent",
                                    "secondary_intents",
                                    "route",
                                    "entities",
                                    "missing_fields",
                                    "expected_behavior",
                                )
                            },
                            ensure_ascii=False,
                        ),
                    },
                ],
            }
            for row in rows
        ),
    )
    population = defaultdict(list)
    for row in rows:
        population[(row["category"], row["language"], row["split"])].append(row)
    rng = random.Random(42)
    queue = [row for group in population.values() for row in rng.sample(group, min(3, len(group)))]
    with (output / "human_evaluation/review_queue.csv").open(
        "w", encoding="utf-8-sig", newline=""
    ) as stream:
        columns = [
            "id",
            "text",
            "category",
            "language",
            "split",
            "intent",
            "route",
            "context",
            "naturalness",
            "label_correct",
            "notes",
        ]
        writer = csv.DictWriter(stream, fieldnames=columns)
        writer.writeheader()
        for row in queue:
            writer.writerow(
                {
                    **{key: row[key] for key in columns[:7]},
                    "context": json.dumps(row["conversation_history"], ensure_ascii=False),
                }
            )
    (output / "human_evaluation/collection_template.csv").write_text(
        "anonymous_id,consent_reference,scenario,elicitation_session,text,language,entity_spans,intent,route\n",
        encoding="utf-8",
    )
    distributions = {
        column: dict(Counter(row[column] for row in rows))
        for column in (
            "category",
            "language",
            "complexity",
            "intent",
            "route",
            "split",
            "support_status",
            "source",
            "requires_llm",
            "requires_clarification",
            "requires_context",
            "human_reviewed",
        )
    }
    distributions["entity_types"] = dict(
        Counter(entity["type"] for row in rows for entity in row["entities"])
    )
    result.update(distributions=distributions, review_queue=len(queue), accepted=len(rows))
    write(output / "reports/dataset_statistics.json", result)
    report = [
        "# FEKRY synthetic intent and routing benchmark",
        "",
        f"Accepted examples: {len(rows):,}. Human-reviewed examples: 0. Review queue: {len(queue)}.",
        "",
        "The test split is a synthetic development benchmark.",
        "",
        "## Validation",
        "",
        *[f"- {key}: {value}" for key, value in result.items() if key != "distributions"],
        "",
    ]
    for column, distribution in distributions.items():
        report.extend(
            [
                f"## {column.replace('_', ' ').capitalize()}",
                "",
                *[f"- {key}: {count:,}" for key, count in distribution.items()],
                "",
            ]
        )
    (output / "reports/quality_report.md").write_text("\n".join(report), encoding="utf-8")
    html_dashboard(output, rows, distributions, result)


def html_dashboard(output, rows, distributions, result):
    head = """<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>FEKRY dataset</title><style>
body{font:16px system-ui;background:#f7f8fa;color:#182535;margin:40px auto;max-width:1100px;padding:0 18px}
section{background:white;border:1px solid #dde4eb;border-radius:12px;padding:18px;margin:12px 0}
label{display:block}input{width:min(100%,520px);font:inherit;padding:10px}
p[dir]{white-space:pre-wrap}details{margin:10px 0}meter{width:160px;margin-inline-end:12px}
</style><main><h1>FEKRY synthetic intent and routing dataset</h1>"""
    parts = [
        head,
        f"<p>{len(rows):,} accepted samples · {result['review_queue']:,} awaiting review</p>",
    ]
    for column, counts in distributions.items():
        parts.append(
            f"<details><summary>{html.escape(column.replace('_', ' ').capitalize())}</summary><ul>"
        )
        for name, count in sorted(counts.items(), key=lambda pair: -pair[1]):
            parts.append(
                f'<li><meter max="{max(counts.values())}" value="{count}"></meter>'
                f"{html.escape(str(name))} · {count:,}</li>"
            )
        parts.append("</ul></details>")
    embedded = json.dumps(
        [
            {key: row[key] for key in ("id", "text", "language", "intent", "route", "split")}
            for row in rows
        ],
        ensure_ascii=False,
    ).replace("<", "\\u003c")
    parts.extend(
        [
            (
                '<h2>Sample explorer</h2><label for="query">Search samples</label><input id="query" type="search">'
                '<p id="matches" aria-live="polite"></p><div id="samples"></div></main>'
            ),
            f'<script id="corpus" type="application/json">{embedded}</script>',
            """<script>
const rows = JSON.parse(document.querySelector('#corpus').textContent);
const query = document.querySelector('#query');
const matches = document.querySelector('#matches');
const samples = document.querySelector('#samples');
function render() {
  const term = query.value.trim().toLocaleLowerCase();
  const results = rows.filter(row => Object.values(row).some(value => value.toLocaleLowerCase().includes(term)));
  matches.textContent = results.length.toLocaleString() + ' matches. Showing up to 50.';
  samples.replaceChildren(...results.slice(0, 50).map(row => {
    const section = document.createElement('section');
    const text = document.createElement('p');
    text.dir = 'auto';
    text.textContent = row.text;
    const metadata = document.createElement('small');
    metadata.textContent = [row.id, row.split, row.language, row.intent, row.route].join(' · ');
    section.append(text, metadata);
    return section;
  }));
}
query.addEventListener('input', render);
render();
</script></html>""",
        ]
    )
    (output / "dataset_dashboard.html").write_text("\n".join(parts), encoding="utf-8")


def build(output):
    output.mkdir(parents=True, exist_ok=True)
    checkpoint = output / "accepted_checkpoint.jsonl"
    features, templates = dataset_inputs()
    inputs = [
        Path(__file__),
        SOURCE / "features.psv",
        SOURCE / "scenarios.psv",
        ROOT / "data/custom/command_values.json",
        ROOT / "configs/routing.yaml",
        ROOT / "ml/decision_models/model_router/__init__.py",
        ROOT / "ml/preprocessing/text/egyptian.py",
        ROOT / "contracts/action_requirements.json",
        *(ROOT / f"data/custom/commands/synthetic-{form}.jsonl" for form in FORMS),
    ]
    signature = hashlib.sha256(b"".join(path.read_bytes() for path in inputs)).hexdigest()
    stamp = output / "checkpoint_version.json"
    if checkpoint.is_file() and read(stamp) == signature:
        rows = [json.loads(line) for line in checkpoint.read_text(encoding="utf-8").splitlines()]
    else:
        with TemporaryDirectory(dir=output) as directory:
            candidate = Path(directory) / "accepted.jsonl"
            jsonl(candidate, generate(features, templates, output))
            candidate.replace(checkpoint)
        write(stamp, signature)
        rows = [json.loads(line) for line in checkpoint.read_text(encoding="utf-8").splitlines()]
    schema = schema_for(rows[0], features)
    quality = validate(rows, features, schema)
    matches = near_duplicates(rows)
    quality.update(
        near_duplicate_candidates_across_splits=len(matches),
        **read(output / "generation_counts.json"),
    )
    write(output / "near_duplicate_candidates.json", matches)
    export(output, rows, schema, features, quality)
    print(json.dumps(quality, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DEFAULT)
    build(parser.parse_args().output.resolve())
