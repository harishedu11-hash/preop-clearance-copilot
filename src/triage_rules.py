"""Deterministic Pre-Op Risk Rule Baseline Over Full Synthea Dataset (Synthetic Data Only).

Non-clinically validated prototype for Clinical AI PM portfolio evaluation.
Do not use for real patient care or clinical decision-making.
"""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Any

DISCLAIMER = (
    "SYNTHETIC DATA ONLY — Non-clinically validated prototype for Clinical AI PM "
    "portfolio evaluation. Not for clinical decision-making."
)

ANTICOAG_ANTIPLATELET_TERMS = (
    "warfarin",
    "apixaban",
    "rivaroxaban",
    "dabigatran",
    "edoxaban",
    "clopidogrel",
    "ticagrelor",
    "prasugrel",
    "aspirin",
    "heparin",
    "enoxaparin",
)

CARDIO_RESP_TERMS = (
    "atrial fibrillation",
    "heart failure",
    "coronary",
    "myocardial",
    "hypertension",
    "copd",
    "asthma",
    "sleep apnea",
    "thrombosis",
    "embolism",
)


def _read_csv_rows(path: Path) -> list[dict[str, str]]:
    with path.open(mode="r", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def _resolve_synthea_csv_dir() -> Path:
    for candidate in (Path("data/synthea_raw/csv"), Path("data/synthea_raw")):
        if (candidate / "patients.csv").exists():
            return candidate
    raise FileNotFoundError("Synthea patients.csv not found under data/synthea_raw.")


def evaluate_synthea_patients(csv_dir: Path, limit: int | None = None) -> list[dict[str, Any]]:
    patients = _read_csv_rows(csv_dir / "patients.csv")
    conditions = _read_csv_rows(csv_dir / "conditions.csv")
    medications = _read_csv_rows(csv_dir / "medications.csv")
    allergies = _read_csv_rows(csv_dir / "allergies.csv")

    cond_by_patient: dict[str, list[str]] = {}
    for row in conditions:
        cond_by_patient.setdefault(row["PATIENT"], []).append(row["DESCRIPTION"])

    meds_by_patient: dict[str, list[str]] = {}
    for row in medications:
        meds_by_patient.setdefault(row["PATIENT"], []).append(row["DESCRIPTION"])

    allergy_by_patient: dict[str, list[str]] = {}
    for row in allergies:
        allergy_by_patient.setdefault(row["PATIENT"], []).append(row["DESCRIPTION"])

    target_patients = patients if limit is None else patients[:limit]
    results: list[dict[str, Any]] = []
    for p in target_patients:
        pid = p["Id"]
        p_meds = meds_by_patient.get(pid, [])
        p_conds = cond_by_patient.get(pid, [])
        p_allergies = allergy_by_patient.get(pid, [])

        med_flags = sorted(
            {
                m
                for m in p_meds
                if any(term in m.lower() for term in ANTICOAG_ANTIPLATELET_TERMS)
            }
        )
        cardio_flags = sorted(
            {
                c
                for c in p_conds
                if any(term in c.lower() for term in CARDIO_RESP_TERMS)
            }
        )
        unique_allergies = sorted(set(p_allergies))

        results.append(
            {
                "patient_id": pid,
                "anticoag_antiplatelet_flags": med_flags,
                "cardio_respiratory_flags": cardio_flags,
                "allergies": unique_allergies,
            }
        )
    return results


if __name__ == "__main__":
    csv_dir = _resolve_synthea_csv_dir()
    summary = evaluate_synthea_patients(csv_dir)
    flagged = [
        r
        for r in summary
        if r["anticoag_antiplatelet_flags"] or r["cardio_respiratory_flags"] or r["allergies"]
    ]
    med_flagged = sum(1 for r in summary if r["anticoag_antiplatelet_flags"])
    cardio_flagged = sum(1 for r in summary if r["cardio_respiratory_flags"])
    allergy_flagged = sum(1 for r in summary if r["allergies"])

    print(DISCLAIMER)
    print(f"Total evaluated synthetic patients: {len(summary)}")
    print(f"Patients with >=1 flag/allergy: {len(flagged)}")
    print(
        f"Breakdown -> Anticoag/Antiplatelet: {med_flagged} | "
        f"Cardio/Respiratory: {cardio_flagged} | Allergies: {allergy_flagged}"
    )
    for item in flagged[:2]:
        print(item)
