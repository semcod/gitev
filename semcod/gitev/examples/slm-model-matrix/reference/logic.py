def ticket_id(text):
    import re

    match = re.fullmatch(r"ticket-([0-9]+)", text)
    if match:
        return int(match.group(1))
    return None


def parse_log(line):
    import shlex

    result = {}
    for word in shlex.split(line):
        key, _, value = word.partition("=")
        result[key] = value
    return result


def batches(items, size):
    if size <= 0:
        raise ValueError("size must be positive")
    result = []
    chunk = []
    for item in items:
        chunk.append(item)
        if len(chunk) == size:
            result.append(chunk)
            chunk = []
    if chunk:
        result.append(chunk)
    return result


def unique(items):
    result = []
    for item in items:
        if item not in result:
            result.append(item)
    return result


def retry_delay(attempt, base, cap):
    if base == 0 or cap == 0:
        return 0
    if attempt >= cap.bit_length():
        return cap
    return min(cap, base << attempt)
