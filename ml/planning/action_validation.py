"""Validate model plans against host-owned state without performing side effects."""

from datetime import date, time
from email.headerregistry import Address


def valid_parameters(parameters):
    try:
        if parameters.get("date_expression") is not None:
            date.fromisoformat(parameters["date_expression"])
        if parameters.get("time_expression") is not None:
            time.fromisoformat(parameters["time_expression"])
        if parameters.get("recipient_email") is not None:
            address = Address(addr_spec=parameters["recipient_email"])
            if not address.username or not address.domain:
                return False
    except (TypeError, ValueError):
        return False
    return True


def validate_action(action, requirements, trusted):
    rule = requirements.get(action["intent"])
    if rule is None or trusted.get("cancelled"):
        return "block"
    parameters = action["parameters"]
    missing = [key for key in rule["required_fields"] if parameters.get(key) in (None, "")]
    if missing or not valid_parameters(parameters):
        return "clarify"
    if trusted.get("outcome_unknown"):
        return "reconcile"
    if action["action_id"] in trusted.get("executed_ids", ()):
        return "block"
    if rule["permission"] and rule["permission"] not in trusted.get("permissions", ()):
        return "block"
    if rule["confirmation_required"]:
        approval = trusted.get("approval") or {}
        if (
            approval.get("action_id") != action["action_id"]
            or approval.get("revision") != action["revision"]
            or approval.get("parameters") != parameters
        ):
            return "preview"
    return "validated"
