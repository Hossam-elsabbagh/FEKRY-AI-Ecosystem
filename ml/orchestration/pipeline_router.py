"""Compose the deterministic routing policies. This module never executes actions."""

from ml.decision_models.dialogue_policy import next_interaction
from ml.decision_models.escalation_policy import next_route
from ml.decision_models.model_router import preferences
from ml.decision_models.result_evaluator import evaluate
from ml.orchestration.model_manager import ModelManager
from ml.orchestration.resource_manager import Resources


class PipelineRouter:
    def __init__(self, settings):
        self.settings = settings
        self.models = ModelManager(settings)

    def route(self, request):
        resources = Resources(
            request["free_memory_mib"],
            frozenset(request["available_models"]),
            frozenset(request["loaded_models"]),
        )
        candidates = []
        if (
            not request["unsupported"]
            and not request["missing_fields"]
            and not request["ambiguous_fields"]
        ):
            for route in preferences(request):
                models = self.models.select(route, resources, request["modality"])
                if models is not None:
                    candidates.append((route, models))
        selected, models = candidates[0] if candidates else (None, ())
        decision = (
            "reject_unsupported"
            if request["unsupported"]
            else "ask_clarification"
            if selected is None
            else None
        )
        return {
            "selected_route": selected,
            "selected_models": list(models),
            "fallback_routes": [route for route, _ in candidates[1:]],
            "requires_generation": request["requires_generation"],
            "requires_context": request["requires_context"],
            "maximum_escalations": self.settings["maximum_escalations"],
            "selection_reason": (
                "Unsupported request"
                if request["unsupported"]
                else "Missing or ambiguous information"
                if request["missing_fields"] or request["ambiguous_fields"]
                else f"First resource-eligible route for {request['modality']}"
                if selected
                else "No compatible model is currently available"
            ),
            "decision": decision,
        }

    def assess(self, request, result, routing, attempted_routes, attempts, elapsed_ms):
        resources = Resources(
            request["free_memory_mib"],
            frozenset(request["available_models"]),
            frozenset(request["loaded_models"]),
        )
        decision = evaluate(result, self.settings)
        fallback = None
        if decision == "escalate_model":
            fallback = next_route(
                routing["fallback_routes"],
                attempted_routes,
                attempts,
                elapsed_ms,
                self.settings,
                lambda route: self.models.select(route, resources, request["modality"]),
            )
            if fallback is None:
                decision = "ask_clarification"
        return {
            "decision": decision,
            "fallback": fallback,
            "interaction": next_interaction(
                decision,
                request["dialogue_act"],
                request["pending_action"],
                result.get("confirmation_required", False),
            ),
        }
