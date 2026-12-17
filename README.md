# Pre-Op & Surgical Clearance Triage Copilot

> **Disclaimer:** **SYNTHETIC DATA ONLY** — Non-clinically validated prototype built on MITRE Synthea (zero-PHI) data for Clinical AI Product Management portfolio demonstration. Not intended for patient care or clinical decision-making.

## Overview
Day-of-surgery cancellations driven by missed anticoagulant holds, unflagged allergies, or incomplete comorbidity workups cost surgical centers **$1,500–$4,000+ per cancelled OR slot**.

This project demonstrates a **Hybrid Clinical AI Triage Copilot** designed for Pre-Admission Testing (PAT) nurses and perioperative teams, pairing a **deterministic safety layer** with an **LLM clinical context layer** (`gemini-3.5-flash-lite` with `gemini-3.5-flash` fallback).

## Key Ablation Findings (Why Hybrid?)
Evaluated across **1,171 synthetic patients** (MITRE Synthea), where deterministic rules flagged **523 patients (44.7%)**: `98` anticoagulant/antiplatelet, `420` cardio/respiratory, and `141` allergy records.

Head-to-head benchmarking (`evals/ablation_benchmark.py`) proved why neither rules nor LLMs alone are safe in clinical workflows:

| Synthetic Case | Deterministic Rules Layer | LLM Context Layer (`gemini-3.5-flash-lite`) | Clinical AI PM Takeaway |
| :--- | :--- | :--- | :--- |
| **`76982e06...`** | Caught *Latex* and *Shellfish* allergies; missed pregnancy & acute infections. | Surfaced **Normal pregnancy**, UTI, pharyngitis, sinusitis, and asked for gestational age. | **LLMs excel at clinical nuance** and generating targeted pre-op clarification questions. |
| **`e4f1bd35...`** | Caught **Warfarin Sodium 5 MG** across the full medication table. | Missed Warfarin due to prompt truncation (`meds[:8]`) and asked if the patient takes blood thinners. | **Safety-critical checks must stay deterministic** to eliminate truncation and hallucination risk. |

## Product & Regulatory Artifacts
* **[Product Requirements Document (`docs/PRD.md`)](docs/PRD.md):** Problem framing, personas, hybrid architecture rationale, functional/non-functional requirements, and OR cancellation ROI model.
* **[Global Regulatory & Safety Matrix (`docs/REGULATORY_SAFETY.md`)](docs/REGULATORY_SAFETY.md):** Classification pathways across US FDA (CDS/SaMD), EU (MDR + EU AI Act), UK (MHRA/DTAC), and India (CDSCO/ABDM), plus FMEA hazard mitigations.
* **[Ablation Benchmark (`evals/ablation_benchmark.py`)](evals/ablation_benchmark.py):** Repeatable latency, fallback, and rules-vs-LLM comparison harness (`evals/ablation_results.json`).

## Tech Stack
* **Data:** MITRE Synthea (1,171 synthetic EHR patients, zero-PHI)
* **Core Engine:** Python 3.12 (`uv`), deterministic rules engine (`src/triage_rules.py`)
* **LLM Layer:** `google-genai` SDK (`gemini-3.5-flash-lite` primary, `gemini-3.5-flash` fallback, explicit HTTP timeouts)
* **UI:** Streamlit with custom clinical SaaS theme and color-coded risk badges (`app.py`)

## Quick Start (Local)
```bash
# 1. Clone and activate environment
git clone [https://github.com/harishedu11-hash/preop-clearance-copilot.git](https://github.com/harishedu11-hash/preop-clearance-copilot.git)
cd preop-clearance-copilot
uv venv && source .venv/bin/activate
uv pip install streamlit google-genai python-dotenv

# 2. Configure API key
cp .env.example .env
# Add your GEMINI_API_KEY inside .env

# 3. Download Synthea sample CSVs into data/synthea_raw/
mkdir -p data/synthea_raw
curl -L "[https://synthetichealth.github.io/synthea-sample-data/downloads/synthea_sample_data_csv_apr2020.zip](https://synthetichealth.github.io/synthea-sample-data/downloads/synthea_sample_data_csv_apr2020.zip)" -o data/synthea_raw/synthea_csv.zip
unzip -o data/synthea_raw/synthea_csv.zip -d data/synthea_raw

# 4. Run the dashboard
streamlit run app.py
```
