import json


def extract_categories(content):
    markers = ['"mainEvents":', '\\"mainEvents\\":']

    start_idx = -1
    for m in markers:
        idx = content.find(m)
        if idx != -1:
            start_idx = idx + len(m)
            break

    if start_idx == -1:
        return {}

    # Find [
    array_start = content.find("[", start_idx)
    if array_start == -1:
        return {}

    # Read until ] with bracket balancing
    balance = 0
    in_string = False
    escape = False
    array_end = -1

    for i in range(array_start, len(content)):
        char = content[i]
        if escape:
            escape = False
            continue
        if char == "\\":
            escape = True
            continue
        if char == '"':
            in_string = not in_string
            continue
        if not in_string:
            if char == "[":
                balance += 1
            elif char == "]":
                balance -= 1
                if balance == 0:
                    array_end = i + 1
                    break

    if array_end == -1:
        return {}

    json_str = content[array_start:array_end]
    categories = {}
    try:
        unescaped = json_str.replace('\\"', '"').replace("\\\\", "\\")
        data = json.loads(unescaped)
        for e in data:
            if "name" in e and "id" in e:
                # Map Name -> Event ID
                categories[e["name"]] = e["id"]
    except Exception:
        pass
    return categories


def filter_candidates(candidates, targets):
    if not targets:
        return candidates

    filtered = []
    for c in candidates:
        # Check by ID or Name
        c_id = c.get("id")
        c_name = c.get("name")

        if c_id in targets or c_name in targets:
            filtered.append(c)

    return filtered
