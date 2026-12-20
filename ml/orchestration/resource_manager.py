from dataclasses import dataclass, field


@dataclass(frozen=True)
class Resources:
    free_memory_mib: int
    available_models: frozenset[str] = field(default_factory=frozenset)
    loaded_models: frozenset[str] = field(default_factory=frozenset)

    def can_fit(self, models, minimum_free_mib):
        return (
            all(model in minimum_free_mib and model in self.available_models for model in models)
            and sum(minimum_free_mib[model] for model in models if model not in self.loaded_models)
            <= self.free_memory_mib
        )
