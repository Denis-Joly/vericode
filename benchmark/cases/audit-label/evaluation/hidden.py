def cases():
    for name in ("close", "review", "archive"):
        for details in ({}, {"internal": [12, "note"]}):
            yield (name, details), "event:" + name
