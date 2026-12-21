def ticket_id(text):
    return text.split("-")[-1]

def parse_log(line):
    return dict(pair.split("=") for pair in line.split())

def batches(items, size):
    return [items]

def unique(items):
    return list(set(items))

def retry_delay(attempt, base, cap):
    return base * attempt

