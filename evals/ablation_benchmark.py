"""Deterministic Rules vs. LLM Ablation Benchmark (Synthetic Data Only).

Non-clinically validated prototype for Clinical AI PM portfolio evaluation.
Do not use for real patient care or clinical decision-making.
"""

from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from google import genai
from google.genai import types

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from triage_rules import DISCLAIMER, _read_csv_rows, _resolve_synthea_csv_dir, evaluate_synthea_patients

PRIMARY_MODEL = "gemini-3.5-flash-lite"
FALLBACK_MODEL = "gemini-3.5-flash"


def build_synthetic_note(
    patient_id: str,
    cond_rows: list[dict[str, str]],
    med_rows: list[dict[str, str]],
    allergy_rows: list[dict[str, str]],
) -> str:
    conds = [r["DESCRIPTION"] for r in cond_rows if r["PATIENT"] == patient_id][:8]
    meds = [r["DESCRIPTION"] for r in med_rows if r["PATIENT"] == patient_id][:8]
    allergies = [r["DESCRIPTION"] for r in allergy_rows if r["PATIENT"] == patient_id]
    return (
        f"SYNTHETIC PRE-OP SUMMARY ({DISCLAIMER})\n"
        f"Patient ID: {patient_id}\n"
        f"Conditions: {', '.join(conds) if conds else 'None recorded'}\n"
        f"Medications: {', '.join(meds) if meds else 'None recorded'}\n"
        f"Allergies: {', '.join(allergies) if allergies else 'None recorded'}\n"
    )


def call_llm_with_fallback(client: genai.Client, prompt: str) -> tuple[str, str, float]:
    start = time.perf_counter()
    cfg = types.GenerateContentConfig(temperature=0.0, max_output_tokens=160)
    last_err: Exception | None = None
    for model_name in (PRIMARY_MODEL, FALLBACK_MODEL):
        try:
            resp = client.models.generate_content(
                model=model_name, contents=prompt, config=cfg
            )
            elapsed_ms = round((time.perf_counter() - start) * 1000, 1)
            return model_name, (resp.text or "").strip(), elapsed_ms
        except Exception as exc:
            last_err = exc
            short_err = str(exc).splitlines()[0][:100]
            print(f"  [{model_name} failed ({short_err}), trying next option...]", flush=True)
            continue
    elapsed_ms = round((time.perf_counter() - start) * 1000, 1)
    return "none_timeout_or_unavailable", f"ERROR: {str(last_err)[:200]}", elapsed_ms


def run_ablation(sample_size: int = 2) -> dict[str, Any]:
    load_dotenv()
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY missing in environment/.env")

    client = genai.Client(
        api_key=api_key,
        http_options=types.HttpOptions(timeout=30_000),
    )
    csv_dir = _resolve_synthea_csv_dir()
    cond_rows = _read_csv_rows(csv_dir / "conditions.csv")
    med_rows = _read_csv_rows(csv_dir / "medications.csv")
    allergy_rows = _read_csv_rows(csv_dir / "allergies.csv")
    rule_rows = [r for r in evaluate_synthea_patients(csv_dir) if r["anticoag_antiplatelet_flags"] or r["allergies"]][:sample_size]

    prompt_template = (
        "Inspect this 100% synthetic pre-op summary. Return strict JSON with keys: "
        "'identified_risks' (list of short strings) and 'missing_info_questions' "
        "(list of up to 2 pre-op questions). Do not invent facts absent from the text.\n\n{note}"
    )

    comparisons: list[dict[str, Any]] = []
    for idx, row in enumerate(rule_rows, start=1):
        pid = row["patient_id"]
        print(f"Processing synthetic patient {idx}/{sample_size} ({pid[:8]}...)...", flush=True)
        note = build_synthetic_note(pid, cond_rows, med_rows, allergy_rows)
        model_used, raw_out, latency_ms = call_llm_with_fallback(
            client, prompt_template.format(note=note)
        )
        print(f"  Finished in {latency_ms}ms using {model_used}.", flush=True)
        comparisons.append(
            {
                "patient_id": pid,
                "deterministic_flags": row,
                "llm_model_used": model_used,
                "llm_latency_ms": latency_ms,
                "llm_raw_output": raw_out,
            }
        )

    report = {
        "disclaimer": DISCLAIMER,
        "sample_size": sample_size,
        "comparisons": comparisons,
    }
    Path("evals/ablation_results.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


if __name__ == "__main__":
    run_ablation(sample_size=2)
