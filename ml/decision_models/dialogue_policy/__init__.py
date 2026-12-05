"""Choose a user interaction for a validated route result."""


def next_interaction(
    decision, dialogue_act, pending, confirmation_required, *, trusted_confirmation=False
):
    if dialogue_act == "cancel":
        return "cancel_action" if pending else "report_result"
    if decision == "ask_clarification":
        return "ask_clarification"
    if decision == "reject_unsupported":
        return "report_unsupported"
    if decision == "escalate_model":
        return "retry_interpretation"
    if pending and dialogue_act in {"provide_information", "correct_information"}:
        return "update_pending_action"
    if confirmation_required:
        return (
            "report_result"
            if trusted_confirmation
            else ("wait_for_confirmation" if pending else "prepare_preview")
        )
    return "report_result"
