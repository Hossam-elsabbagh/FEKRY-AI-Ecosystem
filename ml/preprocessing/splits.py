"""Assign whole groups reproducibly with an explicit held-out test partition."""

import hashlib


def group_splits(groups_by_class, seed):
    result = {}
    for groups in groups_by_class.values():
        ordered = sorted(
            set(groups),
            key=lambda group: (hashlib.sha256(f"{seed}:{group}".encode()).digest(), group),
        )
        if len(ordered) < 3:
            raise ValueError(
                "At least three groups per class are needed for train, validation and test"
            )
        held_out = max(1, round(0.1 * len(ordered)))
        for index, group in enumerate(ordered):
            split = (
                "test" if index < held_out else "validation" if index < 2 * held_out else "train"
            )
            if result.setdefault(group, split) != split:
                raise ValueError(f"Group straddles class assignments: {group}")
    return result
