# Global Regulatory Positioning & Clinical Safety Matrix

> **Disclaimer:** SYNTHETIC DATA ONLY — Non-clinically validated prototype for Clinical AI PM portfolio demonstration.

## 1. Global Regulatory Classification Analysis
Because this tool is designed as a **Human-in-the-Loop (HITL) triage and summarization aid**—and does **not** autonomously clear, cancel, or diagnose patients—its target regulatory posture across major jurisdictions is as follows:

| Jurisdiction | Framework | Target Classification / Pathway | Key Compliance Design Requirements |
| :--- | :--- | :--- | :--- |
| **United States** | FDA 21st Century Cures Act (Section 3060) / CDS Guidance | **Non-Device CDS** (if clinician can independently review the basis for every flag) or **Class II SaMD** if risk-scoring becomes opaque | Show exact source chart text alongside every flag; no "black-box" clearance scores; no time-critical acute intervention. |
| **European Union** | EU MDR (2017/745) & EU AI Act | **Class IIa Medical Device** (MDR Rule 11) + **High-Risk AI System** (EU AI Act Annex I) | Technical documentation, clinical evaluation, human oversight controls, post-market surveillance, and bias/drift monitoring. |
| **United Kingdom** | MHRA Software & AI as a Medical Device (AIaMD) | **Class IIa UKCA** (aligned with IMDRF risk framework) | Transparent intended purpose, pre-determined change control plan (PCCP) for model updates, and DTAC (Digital Technology Assessment Criteria) for NHS deployment. |
| **India** | CDSCO Medical Device Rules (2017) & ABDM | **Class B Software** (CDSCO) + **ABDM / FHIR R4 Interoperability** | Consent-driven health data exchange via ABDM Health Information Exchange; explicit clinical validation prior to hospital deployment. |

## 2. Clinical Hazard & Failure Mode Mitigation (FMEA Summary)

| Hazard / Failure Mode | Clinical Risk | Architectural Mitigation Implemented |
| :--- | :--- | :--- |
| **Missed Anticoagulant (Context Truncation)** | High — Perioperative hemorrhage | **Deterministic Safety Layer** scans 100% of structured medication tables before LLM invocation. |
| **LLM Hallucination (Invented Risk/Med)** | Medium — Alert fatigue / unnecessary delay | Strict JSON schema, `temperature=0.0`, grounding instruction, and expandable raw chart verification in UI. |
| **API Timeout / Model Outage (`503`/`504`)** | Medium — Workflow disruption | Explicit HTTP timeout + automatic model fallback (`gemini-3.5-flash-lite` -> `gemini-3.5-flash`); deterministic flags remain available offline. |
| **Automation Bias (Over-reliance)** | High — Missed unrecorded risk | Prominent prototype/non-clinical disclaimer; tool outputs *clarification questions* rather than a binary "Cleared / Not Cleared" verdict. |
