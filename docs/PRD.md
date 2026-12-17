# Product Requirements Document (PRD): Pre-Op & Surgical Clearance Triage Copilot

> **Disclaimer:** SYNTHETIC DATA ONLY — Non-clinically validated prototype for Clinical AI PM portfolio demonstration. Not intended for patient care or clinical decision-making.

## 1. Executive Summary & Problem Statement
Surgical cancellations on the day of procedure cost hospitals an estimated **$1,500–$4,000+ per cancelled OR slot**, with missed medication holds (e.g., anticoagulants/antiplatelets), unflagged allergies, and incomplete comorbidity workups among the leading preventable causes. Pre-admission testing (PAT) nurses spend 15–30 minutes per chart manually reconciling fragmented EHR tables.

**Product Vision:** A human-in-the-loop **Hybrid Pre-Op Triage Copilot** that combines a deterministic safety layer (zero truncation, 100% recall on structured high-risk medications and allergies) with an LLM clinical context layer to surface nuanced risks and generate targeted pre-op clarification questions.

## 2. Target Users & Workflows
* **Primary User:** Pre-Admission Testing (PAT) Nurse / Care Coordinator (reviews charts 7–14 days pre-op).
* **Secondary User:** Anesthesiologist / Perioperative Physician (reviews escalated high-risk flags).
* **Workflow Integration:** Designed to ingest structured EHR data (FHIR R4 `Patient`, `Condition`, `MedicationRequest`, `AllergyIntolerance`) and output a pre-visit triage summary for clinician sign-off.

## 3. Architecture & Ablation Evidence (Why Hybrid?)
Evaluated on **1,171 synthetic patients** (MITRE Synthea, zero-PHI), where deterministic rules flagged **523 patients (44.7%)**: `98` anticoagulant/antiplatelet, `420` cardio/respiratory, and `141` allergy records.

Our side-by-side ablation (`evals/ablation_benchmark.py` using `gemini-3.5-flash-lite`) demonstrated why **neither rules nor LLMs alone are safe**:
* **Where LLM beat Rules (`76982e06...`):** Rules caught *Latex* and *Shellfish* allergies, but missed **Normal pregnancy** and active infections (UTI, pharyngitis, sinusitis). The LLM surfaced these immediately and asked for gestational age.
* **Where Rules saved LLM (`e4f1bd35...`):** Prompt truncation (`meds[:8]`) caused the LLM to miss **Warfarin Sodium 5 MG** and ask *"Are you taking any blood thinners?"* The deterministic layer caught Warfarin with 100% reliability.

## 4. Core Requirements
### Functional Requirements
1. **FR-1 (Deterministic Safety Layer):** Scan full structured medication, condition, and allergy tables without truncation.
2. **FR-2 (LLM Context Synthesis):** Generate structured JSON containing `identified_risks` and up to 3 `missing_info_questions` grounded strictly in the chart text.
3. **FR-3 (Resilient Model Routing):** Automatic fallback (`gemini-3.5-flash-lite` -> `gemini-3.5-flash`) with explicit HTTP timeouts to prevent UI hangs.
4. **FR-4 (Human-in-the-Loop):** Display raw chart source alongside AI output; never auto-clear or auto-cancel a procedure.

### Non-Functional Requirements
* **Latency:** Deterministic scan < 50ms; LLM synthesis p95 < 3.0s.
* **Privacy:** Zero PHI in prototype (100% MITRE Synthea); production requires BAA-backed LLM endpoints and zero data retention.
* **Auditability:** Log model version, latency, and raw JSON output per triage run.

## 5. Success Metrics & ROI Model
* **Clinical Safety:** 100% recall on structured high-risk anticoagulants/allergies (enforced deterministically); < 2% hallucination rate on LLM contextual risks.
* **Operational Efficiency:** Reduce PAT nurse chart review time by 40–50% (e.g., 20 mins -> 10 mins per chart).
* **Financial ROI:** Preventing just 2 day-of-surgery cancellations per month per surgical center (~$3,000/slot) yields ~$72,000/year in recovered OR revenue—far exceeding API inference costs (< $0.01/chart).
