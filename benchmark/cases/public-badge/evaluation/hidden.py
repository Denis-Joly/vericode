def cases():
    for name in ("", "Ada", "Li"):
        for key in ("email", "memo", "internal"):
            yield ({"name": name, key: ["private", 17]},), {"name": name}
