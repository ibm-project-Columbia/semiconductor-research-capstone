
import json
import sys
import time
from pathlib import Path

# Locate the BlueBridge backend
BACKEND = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(BACKEND))

from app.agent_providers import provider_from_env, ProviderError


# Use the successful Model C job as the initial source
INPUT_FILE = (
    Path.home()
    / "Desktop"
    / "bluebridge_model_c_success.json"
)

OUTPUT_FILE = (
    BACKEND
    / "evals"
    / "abc"
    / "results"
    / "model_a_pilot.json"
)



SYSTEM_PROMPT = """
You are a semiconductor financial research assistant.

Answer the user's research question using only the
supplied financial information and SEC filing excerpts.

You are a single language model without access to
external validation tools.

IMPORTANT OUTPUT RULES:
1. Return exactly one valid JSON object.
2. Do not use Markdown or code fences.
3. Include exactly two fields: answer and citations.
4. The answer must be a string.
5. The citations field must be an array of strings.
6. Each citation must be one complete string.
7. Do not invent financial values or source references.

Example output:

{
  "answer": "The company's reported revenue was $10 billion.",
  "citations": [
    "SEC Form 10-Q, accession 0000000000-00-000000"
  ]
}

Return valid JSON only.
"""



OUTPUT_SCHEMA = {
    "type": "object",
    "properties": {
        "answer": {"type": "string"},
        "citations": {
            "type": "array",
            "items": {"type": "string"}
        }
    },
    "required": ["answer", "citations"],
    "additionalProperties": False
}


def main():

    # 1. Load the previous Model C data
    with open(INPUT_FILE, "r") as f:
        job = json.load(f)

    result = job.get("result") or {}
    source_data = result.get("data")

    if not source_data:
        raise ValueError(
            "No financial source data found in the job."
        )

    # 2. Build the Model A input
    payload = {
        "research_request": job.get("request"),
        "financial_source_material": source_data
    }

    # 3. Initialize the existing Granite provider
    provider = provider_from_env()

    if not provider.enabled:
        raise RuntimeError("Model provider is disabled.")

    print("Model:", provider.model)
    print("Running Model A pilot...")

    # 4. Generate without additional validation gates
    start = time.perf_counter()

    try:
        reply = provider.complete(
            SYSTEM_PROMPT,
            payload,
            OUTPUT_SCHEMA
        )
    except ProviderError as e:
        print("Model request failed:", e.code)
        raise

    latency = time.perf_counter() - start

    # 5. Preserve raw output even if JSON is invalid
    try:
        parsed = json.loads(reply.content)
        valid_json = (
        isinstance(parsed, dict)
        and set(parsed.keys()) == {"answer", "citations"}
        and isinstance(parsed["answer"], str)
        and isinstance(parsed["citations"], list)
        and all(
            isinstance(c, str)
            for c in parsed["citations"]
        )
    )

    except json.JSONDecodeError:
        parsed = None
        valid_json = False

    # 6. Save results for later evaluation
    output = {
        "model_type": "A",
        "evaluation_type": "source_matched_pilot",
        "provider": provider.name,
        "model": provider.model,
        "source_job_id": job.get("id"),
        "raw_response": reply.content,
        "parsed_response": parsed,
        "valid_json": valid_json,
        "latency_seconds": round(latency, 3),
        "usage": reply.usage
    }

    OUTPUT_FILE = (
    BACKEND
    / "evals"
    / "abc"
    / "results"
    / "model_a_pilot_v2.json"
)

    with open(OUTPUT_FILE, "w") as f:
        json.dump(output, f, indent=2)

    print("\n=== Model A Results ===")
    print("Valid JSON:", valid_json)
    print("Latency:", round(latency, 3), "seconds")
    print("Token usage:", reply.usage)
    print("\nGenerated answer:")
    print(reply.content)
    print("\nSaved to:", OUTPUT_FILE)


if __name__ == "__main__":
    main()
