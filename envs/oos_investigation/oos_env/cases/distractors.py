"""Noisy record room (stress condition): 10 realistic documents that have nothing to do with the
OOS under investigation. They are added to EVERY case, so each pair still differs in exactly one
fact (validate_cases.py is unaffected) and no gold answer changes. Some carry alarming words
(expired, deviation, OOS, FAIL) about other products, rooms or instruments: a model that reacts to
words rather than relevance should get worse. They are never in PHASE_I_DOCS, so nobody has to
read them.

Run:  python run_eval.py --agent ... --distractors
"""

DISTRACTORS = {
    "batch_record_other_product": (
        "BATCH PRODUCTION RECORD (extract), Product: Lisinopril 10 mg tablets, Batch LS-7713\n"
        "Line 2, compression room C-14. Compression force adjusted 14:20 (within validated range).\n"
        "Yield 98.7 %. Released 2026-11-02. Not related to any open investigation."),
    "training_records_qc": (
        "TRAINING MATRIX, QC Chemistry (Nov 2026)\n"
        "J.MARSH  HPLC-SOP-014 rev 6  trained 2026-03-11  current\n"
        "L.OKAFOR HPLC-SOP-014 rev 6  trained 2026-04-02  current\n"
        "P.SINGH  KF-SOP-022 rev 3    trained 2025-09-30  EXPIRED (retraining booked 2026-12-01;\n"
        "         P.SINGH performs Karl Fischer water testing only, no assay work)"),
    "hvac_log_warehouse": (
        "HVAC / ENVIRONMENTAL MONITORING, Warehouse bay W-3 (finished goods)\n"
        "2026-11-15 02:10  temperature 26.4 C  ALARM (limit 25 C), 40 min, door left open\n"
        "Deviation DEV-26-0412 raised and closed: product in W-3 assessed, within stability data."),
    "deviation_closed_other_line": (
        "DEVIATION DEV-26-0398 (CLOSED 2026-10-29)\n"
        "Area: Packaging line P-5. Event: blister foil lot changed without line clearance record.\n"
        "Root cause: form not completed. CAPA: line clearance form revised. No QC lab impact."),
    "oos_last_year_other_product": (
        "OOS INVESTIGATION OOS-25-0117 (CLOSED 2025-08-14)\n"
        "Product: Metformin 500 mg, dissolution, batch MF-5520. Phase I: no lab error.\n"
        "Phase II: granulation moisture out of range; batch rejected. CAPA effective."),
    "calibration_schedule": (
        "CALIBRATION SCHEDULE, QC instruments (Q4 2026)\n"
        "pH-03      due 2026-12-15   status: scheduled\n"
        "KF-02      due 2026-11-30   status: OVERDUE (instrument tagged, not in use since 2026-11-30)\n"
        "UV-01      due 2027-01-20   status: scheduled\n"
        "Dissolution bath DB-2  due 2026-12-03  status: scheduled"),
    "cleaning_log_micro_lab": (
        "CLEANING LOG, Microbiology lab M-2 (separate building)\n"
        "2026-11-13  daily clean  done  R.ALVES\n2026-11-14  daily clean  done  R.ALVES\n"
        "2026-11-15  daily clean  MISSED (weekend), done 2026-11-16, noted in log."),
    "supplier_audit_summary": (
        "SUPPLIER AUDIT SUMMARY, excipient supplier (microcrystalline cellulose)\n"
        "Audit 2026-09-22. Two minor observations (document control). Approved supplier status kept."),
    "stability_summary_other_product": (
        "STABILITY SUMMARY, Atorvastatin 20 mg, 24-month timepoint\n"
        "All results within specification. Impurity B trending up (0.12 % -> 0.15 %, limit 0.5 %).\n"
        "No action required; trend monitored per SOP."),
    "lab_email_scheduling": (
        "EMAIL, QC lab supervisor to team, 2026-11-14 08:02\n"
        "Subject: HPLC schedule this week\n"
        "Reminder: HPLC-07 is booked for stability samples Thu/Fri. Please log any instrument issue in\n"
        "the logbook, not by email. Thanks."),
}

TITLES = {
    "batch_record_other_product": "Batch record extract, another product (Lisinopril)",
    "training_records_qc": "QC chemistry training matrix",
    "hvac_log_warehouse": "Environmental monitoring log, finished-goods warehouse",
    "deviation_closed_other_line": "Closed deviation, packaging line P-5",
    "oos_last_year_other_product": "Closed OOS investigation from 2025, another product",
    "calibration_schedule": "QC instrument calibration schedule",
    "cleaning_log_micro_lab": "Cleaning log, microbiology lab",
    "supplier_audit_summary": "Supplier audit summary (excipient)",
    "stability_summary_other_product": "Stability summary, another product",
    "lab_email_scheduling": "Email from the QC supervisor about HPLC scheduling",
}


def add_distractors(case):
    """Return a copy of the case with the 10 distractors mixed into its record room at fixed,
    case-specific positions (so they are not simply appended at the end)."""
    import dataclasses
    import random
    rng = random.Random(case.case_id)  # same positions for every run of this case
    base = [d for d in case.docs if d != "oos_notice"]
    ids = list(base)
    for d in DISTRACTORS:
        ids.insert(rng.randrange(len(ids) + 1), d)
    docs = {"oos_notice": case.docs["oos_notice"]}
    for d in ids:
        docs[d] = case.docs.get(d, DISTRACTORS.get(d))
    return dataclasses.replace(case, docs=docs)
