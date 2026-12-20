from time import perf_counter

import requests

from .chunking import count
from .config import CheckError
from .context_builder import serialize
from .prompts import messages
from .rag_models import Draft

MODEL = "openai/gpt-4.1-mini"
FORMAT = {"type": "json_schema", "json_schema": {
    "name": "melora_readings", "strict": True, "schema": Draft.model_json_schema()}}


def check_generation(cfg, model=MODEL):
    if cfg.generation != MODEL:
        raise CheckError("Unexpected generation model.")
    r = requests.get(cfg.base_url + "/models", timeout=15, allow_redirects=False)
    r.raise_for_status()
    for row in r.json()["data"]:
        if row["id"] == model and "structured_outputs" in row["supported_parameters"]:
            price = row["pricing"]
            if (0 < float(price["prompt"]) <= 4e-7 and 0 < float(price["completion"]) <= 1.6e-6
                    and not float(price.get("request") or 0)):
                return
    raise CheckError("Review current price and schema support.")


def estimate(payload):
    return count(serialize(payload)) + count(serialize(FORMAT)) + 100


def generate(client, req, passages, settings, metrics, *, model=MODEL):
    payload = messages(req, passages)
    tokens = estimate(payload)
    metrics.update(estimated_input=tokens, estimated_max_usd=tokens*4e-7 + settings.max_output*1.6e-6)
    if tokens > 9000:
        raise CheckError("Prompt exceeds safety budget.")
    start = perf_counter()
    try:
        result = client.chat.completions.create(
            model=model, messages=payload, response_format=FORMAT,
            temperature=settings.temperature, max_tokens=settings.max_output,
            extra_body={"provider": {"allow_fallbacks": False, "require_parameters": True}})
    finally:
        metrics["generation_s"] = perf_counter()-start
    usage = getattr(result, "usage", None)
    metrics.update(returned=getattr(result, "model", None), input_tokens=getattr(usage, "prompt_tokens", None),
                   output_tokens=getattr(usage, "completion_tokens", None),
                   generation_usd=getattr(usage, "cost", None))
    if getattr(result, "model", None) != model or not getattr(result, "choices", None):
        raise ValueError("Unexpected generation response")
    choice = result.choices[0]
    if choice.finish_reason != "stop" or not choice.message.content:
        raise ValueError("Incomplete generation")
    return Draft.model_validate_json(choice.message.content)
