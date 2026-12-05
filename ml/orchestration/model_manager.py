class ModelManager:
    """Map each route to executable capability IDs supplied by the caller."""

    def __init__(self, settings):
        self.routes = settings["route_models"]
        self.memory = settings["minimum_free_mib"]

    def select(self, route, resources, modality="text"):
        if route not in self.routes:
            return None
        if route == "rule_based":
            return ()
        candidates = self.routes[route]
        if route == "specialized_nlu":
            candidates = {
                "audio": ["whisper_tiny", "whisper_base"],
                "image": ["tessdata_fast"],
            }.get(modality, candidates)
        elif modality != "text":
            return None
        if route == "hybrid_pipeline":
            return tuple(candidates) if resources.can_fit(candidates, self.memory) else None
        return next(
            ((model,) for model in candidates if resources.can_fit([model], self.memory)), None
        )
