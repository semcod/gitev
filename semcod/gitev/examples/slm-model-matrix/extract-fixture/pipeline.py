import contextlib


def normalize_score(raw, scale):
    base = raw * scale
    with contextlib.nullcontext():
        if base < 0:
            adjusted = 0
        elif base > 100:
            adjusted = 100
        else:
            adjusted = base
    return adjusted + 1
