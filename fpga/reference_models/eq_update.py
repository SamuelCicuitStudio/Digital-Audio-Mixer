# SPDX-License-Identifier: MIT
"""Plan a complete mono preset update. The caller must serialize all writes."""

from dataclasses import dataclass

from floating_point.mono import Bell, edit_steps, mono


@dataclass(frozen=True)
class Upload:
    words: tuple
    commit_address: int
    wait_samples: int


def plan(rate, previous, target, *, drag=False, **settings):
    """A drag can move one existing point. Route other changes through a fade.

    Both states must have the same rate, cut filters and dynamics. Pass None as
    previous when the starting settings are uncertain. Dispatch a new upload
    only after the previous bank has acknowledged completion.
    """

    def image(points):
        return tuple(v & 0xFFFFFFFF for v in mono(rate, points, **settings))

    target = list(target)
    final = image(target)
    if previous is not None and drag:
        original = list(previous)
        image(original)
        changed = [
            i for i, (x, y) in enumerate(zip(original, target, strict=False)) if x != y
        ]
        if len(original) == len(target) and not changed:
            return ()
        if len(original) == len(target) and len(changed) == 1:
            index = changed[0]
            before, after = original[index], target[index]
            if isinstance(before, Bell) and isinstance(after, Bell):
                result = []
                for point in edit_steps(rate, before, after):
                    original[index] = point
                    result.append(Upload(image(original), 0x801, 4))
                return tuple(result)
    return (Upload(final, 0x800, 64),)
