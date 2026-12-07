"""Programmatic access to the pinned local model, shared by pilot and repair engine."""
import hashlib
import json
import time
from pathlib import Path
from typing import Protocol
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[2]
MODEL_API = "http://127.0.0.1:19877"
Messages = list[dict[str, str]]


class Provider(Protocol):
    def complete(self, messages: Messages, seed: int) -> dict: ...


class ContextLimit(ValueError):
    pass


def post_json(path: str, payload: dict) -> dict:
    request = Request(MODEL_API + path, data=json.dumps(payload).encode(),
                      headers={"Content-Type": "application/json"})
    with urlopen(request, timeout=90) as response:
        return json.load(response)


def completion(body: dict) -> dict:
    start = time.monotonic()
    reply = post_json("/v1/chat/completions", body)
    choice = reply["choices"][0]
    return {"request": body, "answer": choice["message"]["content"],
            "finish_reason": choice["finish_reason"], "usage": reply["usage"],
            "seconds": round(time.monotonic() - start, 3), "model": reply["model"]}


def model_environment(config: dict) -> dict:
    with urlopen(MODEL_API + "/props", timeout=10) as response:
        info = json.load(response)
    weights = ROOT / ".local/qwen.gguf"
    if Path(info["model_path"]).resolve() != weights or info["model_alias"] != config["model"]:
        raise RuntimeError("Unexpected local model or alias")
    with weights.open("rb") as handle:
        if hashlib.file_digest(handle, "sha256").hexdigest() != config["model_sha256"]:
            raise RuntimeError("Model file checksum differs from configuration")
    return {"build": info["build_info"], "context": info["default_generation_settings"]["n_ctx"],
            "slots": info["total_slots"],
            "chat_template_sha256": hashlib.sha256(info["chat_template"].encode()).hexdigest()}


class LocalProvider:
    def __init__(self, config: dict):
        if config["max_spend_usd"] != 0:
            raise ValueError("Only zero-fee loopback inference is supported")
        self.config = config

    def complete(self, messages: Messages, seed: int) -> dict:
        body = {key: self.config[key] for key in ("model", "temperature", "max_tokens")}
        body.update(messages=messages, seed=seed)
        prompt = post_json("/apply-template", {"messages": messages})["prompt"]
        tokens = post_json("/tokenize", {"content": prompt, "add_special": True,
                                        "parse_special": True})["tokens"]
        if len(tokens) + body["max_tokens"] > self.config["context_tokens"]:
            raise ContextLimit("Prompt and reserved completion exceed context budget")
        return completion(body)
