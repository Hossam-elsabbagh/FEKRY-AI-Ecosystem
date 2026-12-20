"""Small diagnostic only. These examples were written after training."""

import json

import joblib

from scripts.phase1_baseline import OUT

CASES = [
    ("Put laundry on my to-do list", "create_task"),
    ("What is left on my plate?", "list_tasks"),
    ("Mark the grocery run as done", "complete_task"),
    ("Ping me to call mum at 18:30", "set_reminder"),
    ("Am I free after lunch?", "check_availability"),
    ("Write a note to my professor asking for extra time", "draft_email"),
    ("فاضلي إيه أعمله النهارده؟", "list_tasks"),
    ("فكرني أكلم ماما الساعة ستة", "set_reminder"),
    ("حط المذاكرة في الليستة", "create_task"),
    ("أنا فاضي يوم الخميس؟", "check_availability"),
    ("3andy eh elnaharda fel tasks", "list_tasks"),
    ("e3melly plan lel emte7anat", "generate_study_plan"),
    ("Turn off personal memory", "disable_memory"),
    ("احكيلي نكتة", "unsupported_request"),
    ("Move tomorrow's meeting to next week", "reschedule_event"),
    ("رتبلي وقتي عشان أذاكر فيزياء", "generate_study_plan"),
]

if __name__ == "__main__":
    report = []
    for name in ("logistic", "svm"):
        model = joblib.load(OUT / (name + ".joblib"))
        pred = model.predict([text for text, _ in CASES])
        print(name, sum(p == y for p, (_, y) in zip(pred, CASES)), len(CASES))
        report.extend(
            {"model": name, "text": text, "expected": y, "predicted": str(p)}
            for p, (text, y) in zip(pred, CASES)
        )
    (OUT / "diagnostic.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False), encoding="utf8"
    )
