def cases():
    for value in (None, False, 0, "", "done", 16):
        for key in ("a", "b"):
            yield ({"a": value}, key), value if key == "a" else "missing"
