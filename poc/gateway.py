"""Approval, validation, and idempotent action execution."""

import json
from dataclasses import dataclass
from itertools import pairwise
from uuid import uuid4

from ml.planning.action_validation import validate_action
from poc.connectors import Connector, PreDispatchFailure, ProviderRejected
from poc.store import encoded
from scripts.common import ROOT, read

RULES = read(ROOT / "contracts/action_requirements.json")
LOCAL = {
    "create_task",
    "list_tasks",
    "update_task",
    "complete_task",
    "delete_task",
    "set_reminder",
    "save_preference",
    "get_preferences",
    "disable_memory",
    "draft_email",
    "generate_study_plan",
}
SCOPES = {
    "request_send_email": ("gmail", "gmail.send"),
    "check_availability": ("calendar", "calendar.read"),
    "create_event": ("calendar", "calendar.write"),
    "reschedule_event": ("calendar", "calendar.write"),
}
RULES = {
    intent: RULES[intent] for intent in (LOCAL | SCOPES.keys()) - {"delete_task", "update_task"}
}
RULES.update(
    {
        "delete_task": {
            "required_fields": ["reference"],
            "permission": None,
            "confirmation_required": True,
        },
        "update_task": {
            "required_fields": ["reference", "task_title"],
            "permission": None,
            "confirmation_required": False,
        },
    }
)
FINAL = {"succeeded", "cancelled", "unknown", "dispatching", "failed"}


@dataclass(frozen=True)
class Session:
    scopes: frozenset[str] = frozenset()
    connected: frozenset[str] = frozenset()
    online: bool = True


class Gateway:
    def __init__(self, store, connectors: dict[str, Connector] | None = None):
        self.store = store
        self.connectors = connectors or {}

    def get(self, action_id):
        row = self.store.db.execute("SELECT * FROM actions WHERE id=?", (action_id,)).fetchone()
        if row is None:
            raise ValueError("unknown_action_id")
        return dict(row)

    def propose(self, intents):
        actions = [
            {"action_id": uuid4().hex, "intent": intent, "revision": 1, "parameters": values}
            for intent, values in intents
        ]
        for first, second in pairwise(actions):
            second["depends_on"] = first["action_id"]
        with self.store.transaction():
            self.store.db.executemany(
                "INSERT INTO actions(id,payload,state) VALUES (?,?,'proposed')",
                [(a["action_id"], encoded(a)) for a in actions],
            )
        return actions

    def _change(self, action_id, revision, operation):
        with self.store.transaction():
            row = self.get(action_id)
            action = json.loads(row["payload"])
            if revision != action["revision"] or row["state"] in FINAL:
                raise ValueError("stale_or_closed_action")
            return operation(action, row["payload"])

    def approve(self, action_id, revision):
        def save(_, payload):
            self.store.db.execute("UPDATE actions SET approved=? WHERE id=?", (payload, action_id))

        self._change(action_id, revision, save)

    def revise(self, action_id, revision, changes):
        def save(action, _):
            action["revision"] += 1
            action["parameters"].update(changes)
            self.store.db.execute(
                "UPDATE actions SET payload=?,approved=NULL,state='proposed' WHERE id=?",
                (encoded(action), action_id),
            )
            return action

        return self._change(action_id, revision, save)

    def cancel(self, action_id, revision):
        def save(_, __):
            self.store.db.execute(
                "UPDATE actions SET state='cancelled',approved=NULL WHERE id=?", (action_id,)
            )

        self._change(action_id, revision, save)

    def _result(self, action_id, state, detail=None):
        self.store.db.execute(
            "UPDATE actions SET state=?,result=? WHERE id=?", (state, encoded(detail), action_id)
        )
        return {"action_id": action_id, "status": state, "detail": detail}

    def execute(self, action_id, session=Session()):
        with self.store.transaction():
            row = self.get(action_id)
            state = row["state"]
            if state in FINAL:
                return {
                    "action_id": action_id,
                    "status": {"succeeded": "duplicate", "dispatching": "unknown"}.get(
                        state, state
                    ),
                    "detail": json.loads(row["result"]) if row["result"] else None,
                }
            action = json.loads(row["payload"])
            intent, values = action["intent"], action["parameters"]
            if action.get("depends_on"):
                predecessor = self.get(action["depends_on"])
                if predecessor["state"] != "succeeded":
                    return {"status": "dependency_pending"}
                if values.get("reference") == {"from_previous": "task_id"}:
                    if intent != "complete_task":
                        return {"status": "blocked"}
                    values["reference"] = json.loads(predecessor["result"]).get("task_id")
            external = SCOPES.get(intent)
            if external:
                provider, scope = external
                if provider not in session.connected or provider not in self.connectors:
                    return {"status": "disconnected"}
                if scope not in session.scopes:
                    return {"status": "permission_denied"}
                if not session.online:
                    return {"status": "offline"}
            required = RULES.get(intent, {}).get("required_fields", [])
            if any(
                not isinstance(values.get(k), str) or not values[k].strip()
                for k in required
                if k != "reference" or intent not in {"update_task", "complete_task", "delete_task"}
            ):
                return {"status": "clarification"}
            if "email_body" in values and not isinstance(values["email_body"], str):
                return {"status": "clarification"}
            # The contract validator verifies dates, times, recipient and exact approval payload.
            decision = validate_action(
                action,
                RULES,
                {
                    "permissions": [external[0]] if external else [],
                    "approval": json.loads(row["approved"]) if row["approved"] else None,
                },
            )
            if decision != "validated":
                return {
                    "status": {"clarify": "clarification", "preview": "confirmation_required"}.get(
                        decision, "blocked"
                    )
                }
            if intent in {"update_task", "complete_task", "delete_task"} and (
                type(values["reference"]) is not int or values["reference"] < 1
            ):
                return {"status": "clarification"}
            if not external:
                try:
                    detail = self.store.local(intent, values)
                except ValueError as error:
                    return self._result(action_id, "failed", str(error))
                return self._result(action_id, "succeeded", detail)
            self._result(action_id, "dispatching")

        # This claim survives process loss. An uncertain outcome is never retried automatically.
        try:
            detail = self.connectors[external[0]].execute(intent, values, operation_id=action_id)
            encoded(detail)
            state = "succeeded"
        except PreDispatchFailure:
            state, detail = "retryable", "no provider operation was dispatched"
        except ProviderRejected:
            state, detail = "failed", "provider rejected the request"
        except Exception:  # noqa: BLE001 - unknown connector faults must retain the durable dispatch guard
            state, detail = "unknown", "provider outcome requires reconciliation"
        with self.store.transaction():
            return self._result(action_id, state, detail)

    def execute_plan(self, action_ids, session=Session()):
        outcomes = []
        for action_id in action_ids:
            outcome = self.execute(action_id, session)
            outcomes.append(outcome)
            if outcome["status"] not in {"succeeded", "duplicate"}:
                return {
                    "status": "partial" if len(outcomes) > 1 else outcome["status"],
                    "steps": outcomes,
                }
        return {"status": "succeeded", "steps": outcomes}
