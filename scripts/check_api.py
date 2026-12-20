"""Read-only checks by default. Each paid mode sends at most one request."""
import argparse
import json
import logging
import sys
from pathlib import Path
from time import perf_counter

import openai
import requests
from pinecone import Pinecone, PineconeConnectionError

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from melora.config import CheckError, load_config

CANDIDATES = ("openai/gpt-4.1-mini", "openai/gpt-4.1-nano", "google/gemini-2.5-flash-lite")
TEXT = "Quiet longing, unspoken affection, and the hope of reconnecting with someone."
PROMPT = "Explain the emotional difference between longing and hope in two concise sentences."


def error_message(exc):
    status = (getattr(exc, "status_code", None) or getattr(exc, "status", None)
              or getattr(getattr(exc, "response", None), "status_code", None))
    if status:
        return {400: "Invalid request or unsupported model ID.",
                401: "Authentication failed. Check the private key.",
                402: "Insufficient credits or spending limit reached.",
                403: "Access denied. Check permissions and budget.",
                404: "Model or endpoint unavailable.",
                429: "Rate limit reached. Wait before trying again."}.get(
                    status, "Service request failed. Check provider status.")
    if isinstance(exc, (requests.RequestException, openai.APIConnectionError,
                        PineconeConnectionError, OSError)):
        return "Network failure. Check connectivity and permissions."
    return "Unexpected service response or client failure."


def get(cfg, path):
    result = requests.get(cfg.base_url + path, timeout=20, allow_redirects=False,
                          headers={"Authorization": "Bearer " + cfg.router_key})
    result.raise_for_status()
    return result.json()["data"]


def catalog(cfg, embedding):
    rows = get(cfg, "/embeddings/models" if embedding else "/models")
    return {row["id"]: row for row in rows}


def rates(row):
    prices = row["pricing"]
    return [float(prices.get(k) or 0) * 1e6 for k in ("prompt", "completion")]


def router(cfg):
    if not isinstance(get(cfg, "/key"), dict):
        raise CheckError("Could not verify key metadata.")
    print("OpenRouter key accepted")
    for embedding in (True, False):
        rows = catalog(cfg, embedding)
        for name in ([cfg.embedding] if embedding else CANDIDATES):
            if name not in rows:
                print(name, "unlisted")
                continue
            row = rows[name]
            print(name, "USD/M input/output", rates(row),
                  "structured outputs:", "structured_outputs" in (row.get("supported_parameters") or []))


def indexes(cfg):
    with Pinecone(api_key=cfg.pinecone_key, timeout=15) as pc:
        print("Pinecone indexes", json.dumps(pc.list_indexes().names()))


def validate_vector(vector):
    if len(vector) != 1536:
        raise CheckError(f"Expected 1536 dimensions, received {len(vector)}. Stop before indexing.")


def paid(cfg, embedding):
    name = cfg.embedding if embedding else cfg.generation
    if not name:
        raise CheckError("Set GENERATION_MODEL or pass --model.")
    row = catalog(cfg, embedding).get(name)
    if row is None:
        raise CheckError("Unsupported model ID. Check the OpenRouter catalog.")
    prices = rates(row)
    if not 0 < prices[0] <= (0.02 if embedding else 0.4) or (
            not embedding and not 0 < prices[1] <= 1.6) or float(row["pricing"].get("request") or 0):
        raise CheckError("Price outside smoke test budget. Review model rates.")
    options = {"provider": {"allow_fallbacks": False}}
    with openai.OpenAI(api_key=cfg.router_key, base_url=cfg.base_url,
                       max_retries=0, timeout=30) as client:
        start = perf_counter()
        if embedding:
            result = client.embeddings.create(model=name, input=TEXT,
                                              encoding_format="float", extra_body=options)
        else:
            result = client.chat.completions.create(
                model=name, messages=[{"role": "user", "content": PROMPT}],
                max_tokens=64, extra_body=options)
        elapsed = perf_counter() - start
    usage = result.usage
    incoming = getattr(usage, "prompt_tokens", None)
    outgoing = 0 if embedding else getattr(usage, "completion_tokens", None)
    cost = getattr(usage, "cost", None)
    report = dict(requested=name, returned=result.model, seconds=round(elapsed, 3),
                  input_tokens=incoming, output_tokens=outgoing)
    if cost is not None:
        report["reported_USD"] = cost
    elif incoming is not None and outgoing is not None:
        report["estimated_USD"] = (incoming * prices[0] + outgoing * prices[1]) / 1e6
    if embedding:
        vector = result.data[0].embedding
        report.update(dimensions=len(vector), first_five=vector[:5])
    else:
        choice = result.choices[0]
        report.update(answer=choice.message.content, finish=choice.finish_reason)
    print(json.dumps(report))
    if embedding:
        validate_vector(vector)
    elif not choice.message.content or choice.finish_reason != "stop":
        raise CheckError("Incomplete generation. Review before any further requests.")


def main():
    logging.disable(logging.CRITICAL)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["router", "indexes", "embed", "chat"])
    parser.add_argument("--model")
    args = parser.parse_args()
    try:
        cfg = load_config(model=args.model)
        if args.mode == "router":
            router(cfg)
        elif args.mode == "indexes":
            indexes(cfg)
        else:
            paid(cfg, args.mode == "embed")
    except CheckError as exc:
        sys.exit(str(exc))
    except Exception as exc:
        sys.exit(error_message(exc))


if __name__ == "__main__":
    main()
