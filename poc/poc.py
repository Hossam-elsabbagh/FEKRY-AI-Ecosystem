"""Local language understanding, planning and command-line demonstration."""

import argparse
import json
import re
from pathlib import Path

from ml.preprocessing.text.egyptian import detected_script, normalize
from poc.connectors import MockConnector
from poc.gateway import Gateway, Session
from poc.store import Store
from scripts.common import ROOT, read

PATTERNS = [
    ("list_tasks", r"list (?:my )?tasks|show (?:my )?tasks|اعرض مهامي|وريني مهامي|wariny mahami"),
    (
        "create_task",
        r"(?:add (?:a )?task|create task|ضيف مهمة|اعمل مهمة|ضيف task|deef mohema)\s+(?P<task_title>.+)",
    ),
    ("complete_task", r"(?:complete|finish|خلص|5alas)\s+(?P<reference>.+)"),
    ("delete_task", r"(?:delete task|احذف مهمة)\s+(?P<reference>.+)"),
    ("update_task", r"(?:rename|غير اسم)\s+(?P<reference>.+?)\s+(?:to|لـ)\s+(?P<task_title>.+)"),
    ("set_reminder", r"(?:remind me to|فكرني|fakarny)\s+(?P<task_title>.+)"),
    (
        "check_availability",
        r"(?:check availability|check calendar|شوف المواعيد)\s+(?P<availability_period>.+)",
    ),
    ("create_event", r"(?:create event|اعمل اجتماع|اعمل meeting)\s+(?P<event_title>.+)"),
    ("reschedule_event", r"(?:reschedule event|غير ميعاد)\s+(?P<reference>.+)"),
    ("generate_study_plan", r"(?:study plan for|اعمل خطة مذاكرة لـ?)\s+(?P<subject>.+)"),
    (
        "draft_email",
        r"(?:draft email|اكتب ايميل)\s+(?P<email_subject>[^|]+)(?:\s*\|\s*(?P<email_body>.+))?",
    ),
    (
        "request_send_email",
        r"(?:send email to|ابعت ايميل لـ?)\s+(?P<recipient_email>[^|]+)\s*\|\s*(?P<email_subject>[^|]+)\s*\|\s*(?P<email_body>.+)",
    ),
    (
        "save_preference",
        r"(?:remember|افتكر|eftaker)\s+(?P<preference_key>[^=]+)=(?P<preference_value>.+)",
    ),
    ("get_preferences", r"list preferences|اعرض تفضيلاتي"),
    ("disable_memory", r"disable memory|اقفل الذاكرة"),
]
TIMED = {"set_reminder", "create_event", "reschedule_event"}
REFERENCE_TASKS = {"complete_task", "delete_task", "update_task"}
DATE_TIME = re.compile(
    r"(?:\s+(?:on|يوم))?\s+(?P<date_expression>\d{4}-\d{2}-\d{2})(?:\s+(?:at|الساعة|elsa3a))?(?:\s+(?P<time_expression>\d{1,2}:\d{2}))?$"
)
CORRECTION = re.compile(
    r"(?:move it to|change it to|خليها|5aleha)\s+(?P<time_expression>\d{1,2}:\d{2})", re.IGNORECASE
)
DATE_CORRECTION = re.compile(
    r"(?:move it to|change it to|خليها|5aleha)\s+(?P<date_expression>\d{4}-\d{2}-\d{2})"
    r"(?:\s+(?:at|الساعة)\s+(?P<time_expression>\d{1,2}:\d{2}))?",
    re.IGNORECASE,
)
CANCEL = {"cancel", "الغيه", "الغي", "el8y"}
COMPOUND = re.compile(r"\s+(?:and then|وبعدين|w ba3den)\s+", re.IGNORECASE)


def understand(text, predict=None, fallback=None, threshold=0.65):
    for intent, pattern in PATTERNS:
        match = re.fullmatch(pattern, text, re.IGNORECASE)
        if match:
            values = {k: v.strip() for k, v in match.groupdict().items() if v is not None}
            if intent in TIMED:
                key = next(iter(values))
                timestamp = DATE_TIME.search(values[key])
                if timestamp:
                    values[key] = values[key][: timestamp.start()].strip()
                    values.update({k: v for k, v in timestamp.groupdict().items() if v is not None})
                    if "time_expression" in values:
                        values["time_expression"] = values["time_expression"].zfill(5)
            specialty = {
                "generate_study_plan": "specialized_planner",
                "draft_email": "specialized_drafter",
            }
            return specialty.get(intent, "rule_based"), intent, values
    if predict:
        intent, confidence = predict(text)
        if confidence >= threshold:
            return "classifier_clarification", intent, None
    if fallback:
        return "llm_clarification", fallback(text), None
    return ("clarification" if predict else "unsupported"), None, None


class Assistant:
    def __init__(self, store, gateway, predict=None, fallback=None):
        self.store, self.gateway = store, gateway
        self.predict, self.fallback = predict, fallback

    def follow_up(self, correction):
        pending = self.store.context("last_plan")
        question = {"status": "clarification", "question": "Which pending action should change?"}
        if not pending:
            return question
        action = json.loads(self.gateway.get(pending[-1])["payload"])
        try:
            if correction:
                if action["intent"] not in TIMED:
                    return question
                fields = {
                    key: value for key, value in correction.groupdict().items() if value is not None
                }
                if "time_expression" in fields:
                    fields["time_expression"] = fields["time_expression"].zfill(5)
                revised = self.gateway.revise(action["action_id"], action["revision"], fields)
                return {"status": "revised", "actions": [revised]}
            self.gateway.cancel(action["action_id"], action["revision"])
            return {"status": "cancelled", "action_id": action["action_id"]}
        except ValueError:
            return question

    def submit(self, raw):
        text = normalize(raw, "nlu").strip()
        if not text:
            return {"status": "clarification", "question": "What would you like FEKRY to do?"}
        correction = CORRECTION.fullmatch(text) or DATE_CORRECTION.fullmatch(text)
        if correction or text.casefold() in CANCEL:
            return self.follow_up(correction)

        routes, intents = [], []
        command, separator, body = text.partition("|")
        parts = COMPOUND.split(command)
        parts[-1] = (parts[-1] + separator + body).strip()
        for part in parts:
            route, intent, values = understand(part, self.predict, self.fallback)
            if values is None:
                return {
                    "status": "unsupported" if route == "unsupported" else "clarification",
                    "suggested_intent": intent,
                    "route": route,
                    "question": "Please specify the action and its details.",
                }
            if intent in REFERENCE_TASKS:
                if (
                    intent == "complete_task"
                    and values["reference"].casefold() == "it"
                    and intents
                    and intents[-1][0] == "create_task"
                ):
                    ref = {"from_previous": "task_id"}
                else:
                    ref = self.store.task_reference(values["reference"])
                if ref is None:
                    return {"status": "clarification", "question": "Which task do you mean?"}
                values["reference"] = ref
            intents.append((intent, values))
            routes.append(route)
        actions = self.gateway.propose(intents)
        with self.store.transaction():
            self.store.set_context("last_plan", [a["action_id"] for a in actions])
        return {
            "status": "proposed",
            "actions": actions,
            "routes": routes,
            "script": detected_script(text),
        }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, default=ROOT / ".cache/poc/desktop.sqlite")
    parser.add_argument(
        "--mock-connected", action="store_true", help="Use simulated authorized Gmail and Calendar"
    )
    parser.add_argument("--offline", action="store_true")
    parser.add_argument(
        "--trusted-classifier", type=Path, help="Locally produced FEKRY joblib bundle"
    )
    parser.add_argument(
        "--local-llm-root",
        type=Path,
        help="Workspace containing the pinned llama.cpp and Qwen artifacts",
    )
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("submit").add_argument("text")
    commands.add_parser("run").add_argument("ids", nargs="+")
    for command in ("approve", "cancel"):
        child = commands.add_parser(command)
        child.add_argument("id")
        child.add_argument("revision", type=int)
    args = parser.parse_args()
    args.db.parent.mkdir(parents=True, exist_ok=True)
    connectors = (
        {name: MockConnector() for name in ("gmail", "calendar")} if args.mock_connected else {}
    )
    session = Session(
        frozenset({"gmail.send", "calendar.read", "calendar.write"}),
        frozenset(connectors),
        not args.offline,
    )
    with Store(args.db) as store:
        gateway = Gateway(store, connectors)
        if args.command == "submit":
            output = Assistant(
                store,
                gateway,
                classifier(args.trusted_classifier),
                local_fallback(args.local_llm_root),
            ).submit(args.text)
        elif args.command == "run":
            output = gateway.execute_plan(args.ids, session)
        else:
            getattr(gateway, args.command)(args.id, args.revision)
            output = {
                "status": "approved" if args.command == "approve" else "cancelled",
                "id": args.id,
            }
    print(json.dumps(output, indent=2))


def classifier(path):
    if not path:
        return None
    import joblib

    model = joblib.load(path)["model"]

    def predict(text):
        votes = model.predict_proba([text])[0]
        index = int(votes.argmax())
        return str(model.classes_[index]), float(votes[index])

    return predict


def local_fallback(path):
    if not path:
        return None
    from subprocess import TimeoutExpired

    from scripts.mission_routing_eval import llm_decision

    labels = [*read(ROOT / "contracts/action_requirements.json"), "unsupported_request"]

    def suggest(text):
        try:
            intent, _, _, valid = llm_decision(text, labels, 42, workspace=path)
        except (OSError, ValueError, TimeoutExpired):
            return None
        return intent if valid else None

    return suggest


if __name__ == "__main__":
    main()
