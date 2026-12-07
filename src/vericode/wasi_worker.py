"""Child process hosting a single capability-limited CPython guest."""
import json
import resource
import sys
from pathlib import Path

import wasmtime as wasm

GUEST = """
import json, sys
from contextlib import redirect_stdout

job = json.load(sys.stdin)
scope = {"__name__": "solution"}
rows = []
with redirect_stdout(sys.stderr):
    exec(compile(job["source"], "solution.py", "exec"), scope)
    function = scope[job["entrypoint"]]
    for arguments in job["inputs"]:
        try:
            value = function(*arguments)
            rows.append(json.dumps({"value": value}, allow_nan=False))
        except Exception as error:
            rows.append(json.dumps({"error": type(error).__name__}))
print("[" + ",".join(rows) + "]")
"""


def execute(directory: Path, runtime: Path, limits: dict) -> str:
    resource.setrlimit(resource.RLIMIT_FSIZE, (limits["output_bytes"], limits["output_bytes"]))
    config = wasm.Config()
    config.consume_fuel = True
    engine = wasm.Engine(config)
    module = wasm.Module.from_file(engine, str(runtime / "python.wasm"))
    store = wasm.Store(engine)
    store.set_limits(memory_size=limits["memory_bytes"])
    store.set_fuel(limits["fuel"])
    wasi = wasm.WasiConfig()
    wasi.argv = ["python", "-P", "-B", "-S", "-c", GUEST]
    wasi.env = [("PYTHONHOME", "/runtime"), ("PYTHONHASHSEED", "17")]
    wasi.preopen_dir(str(runtime / "lib"), "/runtime/lib", fs_mutable=False)
    wasi.stdin_file = str(directory / "input")
    wasi.stdout_file = str(directory / "out")
    wasi.stderr_file = str(directory / "err")
    store.set_wasi(wasi)
    linker = wasm.Linker(engine)
    linker.define_wasi()
    instance = linker.instantiate(store, module)
    try:
        instance.exports(store)["_start"](store)
    except wasm.ExitTrap as error:
        if error.code:
            return "runtime_error"
    except wasm.Trap as error:
        if error.trap_code == wasm.TrapCode.OUT_OF_FUEL:
            return "fuel_limit"
        return "guest_trap"
    return "ok"


if __name__ == "__main__":
    print(execute(Path(sys.argv[1]), Path(sys.argv[2]), json.loads(sys.argv[3])))
