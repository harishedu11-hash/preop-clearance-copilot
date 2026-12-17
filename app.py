"""Pre-Op & Surgical Clearance Triage Copilot (Synthetic Data Only).

Non-clinically validated prototype for Clinical AI PM portfolio demonstration.
Do not use for real patient care or clinical decision-making.
"""

from __future__ import annotations

import html
import json
import os
import sys
import time
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv
from google import genai
from google.genai import types

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))
from triage_rules import (
    DISCLAIMER,
    _read_csv_rows,
    _resolve_synthea_csv_dir,
    evaluate_synthea_patients,
)

PRIMARY_MODEL = "gemini-3.5-flash-lite"
FALLBACK_MODEL = "gemini-3.5-flash"

st.set_page_config(
    page_title="Pre-Op Clearance Copilot (Synthetic)",
    page_icon="🩺",
    layout="wide",
)

st.markdown(
    """
    <style>
    .block-container { padding-top: 1.5rem; padding-bottom: 2rem; max-width: 1200px; }
    .hero-banner {
        background: linear-gradient(135deg, #0F172A 0%, #0F766E 100%);
        color: #FFFFFF;
        padding: 1.5rem 1.75rem;
        border-radius: 14px;
        margin-bottom: 1rem;
        box-shadow: 0 4px 14px rgba(15, 23, 42, 0.12);
    }
    .hero-banner h1 { margin: 0; font-size: 1.75rem; font-weight: 700; color: #FFFFFF; }
    .hero-banner p { margin: 0.35rem 0 0 0; font-size: 0.95rem; color: #CCFBF1; }
    .disclaimer-bar {
        background-color: #FFFBEB;
        border-left: 4px solid #D97706;
        color: #92400E;
        padding: 0.7rem 1rem;
        border-radius: 8px;
        font-size: 0.85rem;
        margin-bottom: 1.25rem;
    }
    .clinical-card {
        background-color: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 12px;
        padding: 1.25rem 1.4rem;
        box-shadow: 0 1px 4px rgba(15, 23, 42, 0.05);
        margin-bottom: 1rem;
    }
    .card-title {
        font-size: 1.1rem;
        font-weight: 700;
        color: #0F172A;
        margin-bottom: 0.25rem;
    }
    .card-subtitle {
        font-size: 0.85rem;
        color: #64748B;
        margin-bottom: 1rem;
    }
    .section-label {
        font-size: 0.8rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.04em;
        color: #475569;
        margin-top: 0.85rem;
        margin-bottom: 0.4rem;
    }
    .pill {
        display: inline-block;
        padding: 0.28rem 0.65rem;
        border-radius: 999px;
        font-size: 0.82rem;
        font-weight: 600;
        margin: 0.18rem 0.25rem 0.18rem 0;
    }
    .pill-red { background-color: #FEE2E2; color: #991B1B; border: 1px solid #FECACA; }
    .pill-amber { background-color: #FEF3C7; color: #92400E; border: 1px solid #FDE68A; }
    .pill-blue { background-color: #DBEAFE; color: #1E40AF; border: 1px solid #BFDBFE; }
    .pill-gray { background-color: #F1F5F9; color: #475569; border: 1px solid #E2E8F0; }
    .pill-teal { background-color: #CCFBF1; color: #115E59; border: 1px solid #99F6E4; }
    .question-box {
        background-color: #F8FAFC;
        border-left: 3px solid #0F766E;
        padding: 0.6rem 0.85rem;
        border-radius: 6px;
        margin-bottom: 0.5rem;
        font-size: 0.9rem;
        color: #1E293B;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


def render_pills(items: list[str], css_class: str, empty_text: str = "None detected") -> str:
    if not items:
        return f'<span class="pill pill-gray">{html.escape(empty_text)}</span>'
    return "".join(
        f'<span class="pill {css_class}">{html.escape(item)}</span>' for item in items
    )


@st.cache_data
def load_synthea_cohort():
    csv_dir = _resolve_synthea_csv_dir()
    summary = evaluate_synthea_patients(csv_dir)
    flagged = [
        r
        for r in summary
        if r["anticoag_antiplatelet_flags"] or r["cardio_respiratory_flags"] or r["allergies"]
    ]
    cond_rows = _read_csv_rows(csv_dir / "conditions.csv")
    med_rows = _read_csv_rows(csv_dir / "medications.csv")
    allergy_rows = _read_csv_rows(csv_dir / "allergies.csv")
    return summary, flagged, cond_rows, med_rows, allergy_rows


def build_patient_note(patient_id: str, cond_rows, med_rows, allergy_rows) -> str:
    conds = sorted({r["DESCRIPTION"] for r in cond_rows if r["PATIENT"] == patient_id})[:15]
    meds = sorted({r["DESCRIPTION"] for r in med_rows if r["PATIENT"] == patient_id})[:15]
    allergies = sorted({r["DESCRIPTION"] for r in allergy_rows if r["PATIENT"] == patient_id})
    return (
        f"Patient ID: {patient_id}\n"
        f"Conditions: {', '.join(conds) if conds else 'None recorded'}\n"
        f"Medications: {', '.join(meds) if meds else 'None recorded'}\n"
        f"Allergies: {', '.join(allergies) if allergies else 'None recorded'}\n"
    )


def run_llm_triage(note: str) -> tuple[str, dict | str, float]:
    load_dotenv()
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        return "none", "GEMINI_API_KEY not found in .env", 0.0

    client = genai.Client(api_key=api_key, http_options=types.HttpOptions(timeout=20_000))
    cfg = types.GenerateContentConfig(temperature=0.0, max_output_tokens=256)
    prompt = (
        "Inspect this 100% synthetic pre-op summary. Return strict JSON with keys: "
        "'identified_risks' (list of short strings) and 'missing_info_questions' "
        "(list of up to 3 pre-op clarification questions). Do not invent facts absent from the text.\n\n"
        f"{note}"
    )

    start = time.perf_counter()
    for model_name in (PRIMARY_MODEL, FALLBACK_MODEL):
        try:
            resp = client.models.generate_content(model=model_name, contents=prompt, config=cfg)
            elapsed_ms = round((time.perf_counter() - start) * 1000, 1)
            raw = (resp.text or "").strip().removeprefix("```json").removesuffix("```").strip()
            try:
                return model_name, json.loads(raw), elapsed_ms
            except json.JSONDecodeError:
                return model_name, raw, elapsed_ms
        except Exception:
            continue
    elapsed_ms = round((time.perf_counter() - start) * 1000, 1)
    return "unavailable", "All Gemini models timed out or failed.", elapsed_ms


# Header & Disclaimer
st.markdown(
    """
    <div class="hero-banner">
        <h1>🩺 Pre-Op & Surgical Clearance Triage Copilot</h1>
        <p>Hybrid Clinical AI Architecture: Deterministic Safety Layer + LLM Context Synthesis</p>
    </div>
    """,
    unsafe_allow_html=True,
)
st.markdown(f'<div class="disclaimer-bar">⚠️ <strong>Prototype Notice:</strong> {html.escape(DISCLAIMER)}</div>', unsafe_allow_html=True)

summary, flagged, cond_rows, med_rows, allergy_rows = load_synthea_cohort()

m1, m2, m3, m4 = st.columns(4)
m1.metric("Synthea Cohort", f"{len(summary):,}")
m2.metric("Rule-Flagged Patients", f"{len(flagged):,}")
m3.metric("Flag Rate", f"{(len(flagged) / len(summary) * 100):.1f}%")
m4.metric("PHI Risk", "Zero (Synthetic)")

st.markdown("")

options = {
    f"Patient {r['patient_id'][:8]}  •  Anticoag: {len(r['anticoag_antiplatelet_flags'])}  |  Cardio/Resp: {len(r['cardio_respiratory_flags'])}  |  Allergies: {len(r['allergies'])}": r
    for r in flagged[:50]
}
selected_label = st.selectbox("Select a Flagged Synthetic Patient (Top 50):", list(options.keys()))
selected_row = options[selected_label]
pid = selected_row["patient_id"]
patient_note = build_patient_note(pid, cond_rows, med_rows, allergy_rows)

with st.expander("📄 Inspect Raw Synthetic Chart Summary", expanded=False):
    st.code(patient_note, language="text")

col_rules, col_llm = st.columns(2, gap="large")

with col_rules:
    rules_html = f"""
    <div class="clinical-card">
        <div class="card-title">1. Deterministic Safety Layer</div>
        <div class="card-subtitle">Full-table keyword scan — zero truncation, 100% reproducible.</div>
        <div class="section-label">Anticoagulant / Antiplatelet Flags</div>
        <div>{render_pills(selected_row["anticoag_antiplatelet_flags"], "pill-red")}</div>
        <div class="section-label">Cardio / Respiratory Comorbidities</div>
        <div>{render_pills(selected_row["cardio_respiratory_flags"], "pill-amber")}</div>
        <div class="section-label">Recorded Allergies</div>
        <div>{render_pills(selected_row["allergies"], "pill-blue")}</div>
    </div>
    """
    st.markdown(rules_html, unsafe_allow_html=True)

with col_llm:
    st.markdown(
        f"""
        <div class="clinical-card" style="margin-bottom: 0.75rem;">
            <div class="card-title">2. LLM Clinical Context Layer</div>
            <div class="card-subtitle">Powered by <code>{PRIMARY_MODEL}</code> (fallback: <code>{FALLBACK_MODEL}</code>) — surfaces broader clinical nuance &amp; missing-info questions.</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    if st.button("✨ Run LLM Pre-Op Synthesis", type="primary", use_container_width=True):
        with st.spinner("Analyzing synthetic chart..."):
            model_used, output, latency_ms = run_llm_triage(patient_note)
        st.caption(f"Completed in **{latency_ms} ms** using `{model_used}`")
        if isinstance(output, dict):
            risks_html = render_pills(output.get("identified_risks", []), "pill-teal", "No additional risks")
            questions = output.get("missing_info_questions", [])
            q_html = "".join(
                f'<div class="question-box">{html.escape(q)}</div>' for q in questions
            ) or '<span class="pill pill-gray">No clarification questions generated</span>'
            st.markdown(
                f"""
                <div class="clinical-card">
                    <div class="section-label" style="margin-top: 0;">Additional Contextual Risks</div>
                    <div>{risks_html}</div>
                    <div class="section-label">Recommended Pre-Op Clarification Questions</div>
                    <div>{q_html}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        else:
            st.error(str(output))
