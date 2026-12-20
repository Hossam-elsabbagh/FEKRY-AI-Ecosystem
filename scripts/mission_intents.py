"""Build the reviewed-work queue for intents missing from Phase 01."""

import json

from ml.preprocessing.text.egyptian import normalize
from scripts.common import CACHE, config

FORMS = ("egyptian_arabic", "english", "arabic_english_mixed", "arabizi")
SCENARIOS = (
    (
        ("CREATE_ALARM",),
        "time_expression",
        "new_request",
        (
            ("ظبط المنبه بكرة الساعة سبعة", "الساعة سبعة", "07:00"),
            ("Set my alarm for 7 AM tomorrow.", "7 AM", "07:00"),
            ("حط alarm بكرة الساعة سبعة", "الساعة سبعة", "07:00"),
            ("7ot el monabeh bokra el sa3a 7", "el sa3a 7", "07:00"),
        ),
    ),
    (
        ("DELETE_REMINDER",),
        "reference",
        "new_request",
        (
            ("امسح تذكير فاتورة النت", "فاتورة النت", None),
            ("Delete the internet bill reminder.", "internet bill", None),
            ("امسح reminder فاتورة النت", "فاتورة النت", None),
            ("emsa7 tazkeer fatooret el net", "fatooret el net", None),
        ),
    ),
    (
        ("SEARCH_SPOTIFY",),
        "subject",
        "new_request",
        (
            ("دور على عمرو دياب على سبوتيفاي", "عمرو دياب", "عمرو دياب"),
            ("Find Amr Diab on Spotify.", "Amr Diab", "عمرو دياب"),
            ("اعمل search لعمرو دياب على Spotify", "عمرو دياب", "عمرو دياب"),
            ("dawar 3ala amr diab 3ala Spotify", "amr diab", "عمرو دياب"),
        ),
    ),
    (
        ("PLAY_SPOTIFY_MUSIC",),
        "subject",
        "new_request",
        (
            ("شغل أغاني منير على سبوتيفاي", "منير", "محمد منير"),
            ("Play Mohamed Mounir on Spotify.", "Mohamed Mounir", "محمد منير"),
            ("شغّل أغاني منير على Spotify", "منير", "محمد منير"),
            ("shaghal aghany Mounir 3ala Spotify", "Mounir", "محمد منير"),
        ),
    ),
    (
        ("SEARCH_YOUTUBE",),
        "topic",
        "new_request",
        (
            ("دور على شرح التفاضل على يوتيوب", "التفاضل", "التفاضل"),
            ("Find a calculus tutorial on YouTube.", "calculus", "التفاضل"),
            ("دورلي على calculus tutorial على YouTube", "calculus", "التفاضل"),
            ("dawar 3ala shar7 el tafadol 3ala YouTube", "el tafadol", "التفاضل"),
        ),
    ),
    (
        ("PLAY_YOUTUBE_VIDEO",),
        "reference",
        "follow_up",
        (
            ("شغّل تاني فيديو من نتيجة البحث", "تاني فيديو", 2),
            ("Play the second video from the results.", "second video", 2),
            ("شغّل تاني video من نتائج YouTube", "تاني video", 2),
            ("shaghal tany video men natayeg YouTube", "tany video", 2),
        ),
    ),
    (
        ("GENERAL_QUESTION",),
        "topic",
        "new_request",
        (
            ("إيه الفرق بين الكسوف والخسوف؟", "الكسوف والخسوف", None),
            (
                "What is the difference between solar and lunar eclipses?",
                "solar and lunar eclipses",
                None,
            ),
            ("إيه الفرق بين solar وlunar eclipse؟", "solar وlunar eclipse", None),
            ("eh el far2 ben el kosouf wel khosouf?", "el kosouf wel khosouf", None),
        ),
    ),
    (
        ("MULTI_STEP_REQUEST", "CHECK_CALENDAR", "CREATE_REMINDER"),
        "reminder_offset",
        "new_request",
        (
            ("شوف ميعاد الاجتماع وفكرني قبله بنص ساعة", "بنص ساعة", 30),
            ("Find the meeting and remind me 30 minutes before it.", "30 minutes", 30),
            ("شوف ميعاد الـmeeting وفكرني قبله بنص ساعة", "بنص ساعة", 30),
            ("shof me3ad el meeting we fakarny ablaha bnos sa3a", "bnos sa3a", 30),
        ),
    ),
    (
        ("CLARIFICATION",),
        "time_expression",
        "correction",
        (
            ("لا، خليها الساعة ستة بدل خمسة", "الساعة ستة", None),
            ("Actually, make it six instead of five.", "six", None),
            ("لا، خلي الـmeeting الساعة ستة", "الساعة ستة", None),
            ("la2 khaleha el sa3a 6 badal 5", "el sa3a 6", None),
        ),
    ),
    (
        ("CANCEL_ACTION",),
        "reference",
        "cancel",
        (
            ("ألغي الإرسال اللي كنا هننفذه", "الإرسال", None),
            ("Cancel the email we were about to send.", "the email", None),
            ("ألغي إرسال الـemail ده", "الـemail ده", None),
            ("el8y ersal el email da", "el email da", None),
        ),
    ),
    (
        ("UNKNOWN",),
        None,
        "needs_context",
        (
            ("اعمل ده بسرعة", None, None),
            ("Do that quickly.", None, None),
            ("اعمل الـthing ده بسرعة", None, None),
            ("e3mel da besor3a", None, None),
        ),
    ),
    (
        ("UNSUPPORTED_REQUEST",),
        None,
        "new_request",
        (
            ("شغّل الغسالة على البرنامج السريع", None, None),
            ("Start the washing machine on its quick cycle.", None, None),
            ("شغّل الغسالة على quick mode", None, None),
            ("shaghal el ghassala 3ala el barnamg el saree3", None, None),
        ),
    ),
)


def create():
    taxonomy = config("intent_taxonomy_v2")
    path = CACHE / "dataset-mission/intent-v2-review.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    with path.open("w", encoding="utf-8") as stream:
        for scenario, (intents, entity, dialogue, variants) in enumerate(SCENARIOS, 1):
            if not set(intents).issubset(taxonomy["intents"]):
                raise ValueError("Unknown annotation label")
            for form, (text, span, value) in zip(FORMS, variants, strict=True):
                entities = []
                if entity:
                    start = text.index(span)
                    entities.append(
                        {
                            "type": entity,
                            "start": start,
                            "end": start + len(span),
                            "text": span,
                            "normalized_value": value,
                        }
                    )
                row = {
                    "id": f"FEKRY-V2-{scenario:02d}-{form}",
                    "group_id": f"FEKRY-V2-{scenario:02d}",
                    "taxonomy_version": taxonomy["version"],
                    "language_form": form,
                    "text": text,
                    "text_normalized": normalize(text, "nlu"),
                    "intents": intents,
                    "dialogue_case": dialogue,
                    "entities": entities,
                    "source": "illustrative_synthetic",
                    "review_status": "pending_human_review",
                    "split": "unassigned",
                }
                stream.write(json.dumps(row, ensure_ascii=False) + "\n")
                count += 1
    return {
        "rows": count,
        "taxonomy_labels": len(taxonomy["intents"]),
        "path": str(path.relative_to(CACHE)),
    }
