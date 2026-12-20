"""Bound fallback attempts and re-check capabilities at escalation time."""


def next_route(fallbacks, attempted_routes, attempts, elapsed_ms, settings, selector):
    if attempts >= settings["maximum_escalations"] or elapsed_ms >= settings["timeout_ms"]:
        return None
    for route in fallbacks:
        if route not in attempted_routes:
            models = selector(route)
            if models is not None:
                return route, models
    return None
