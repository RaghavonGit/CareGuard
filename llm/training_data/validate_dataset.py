#!/usr/bin/env python3
"""
Standalone quality report for care_plans.jsonl.
Run with: python -m llm.training_data.validate_dataset
Python 3.10 compatible.
"""

import json
import random
from collections import Counter
from pathlib import Path

DATA_FILE = Path(__file__).parent / "care_plans.jsonl"


def hba1c_label(val):
    if val < 6.5:
        return "well controlled"
    elif val < 8.0:
        return "borderline controlled"
    elif val < 10.0:
        return "poorly controlled"
    else:
        return "critically uncontrolled"


def load_examples():
    examples = []
    with open(DATA_FILE, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                examples.append(json.loads(line))
    return examples


def section(title):
    print("\n" + title)
    print("-" * len(title))


def main():
    print("=" * 62)
    print("  CareGuard Fine-Tuning Dataset — Quality Report")
    print("=" * 62)

    if not DATA_FILE.exists():
        print("\n[ERROR] care_plans.jsonl not found. Run generate_dataset.py first.")
        return

    examples = load_examples()

    # ── 1. Total count ────────────────────────────────────
    section("Total examples")
    count = len(examples)
    status = "PASS" if count == 150 else "FAIL (expected 150)"
    print("  {} — [{}]".format(count, status))

    # ── 2. Risk level distribution ───────────────────────
    section("Risk level distribution")
    risk_counts = Counter(ex["metadata"]["risk_level"] for ex in examples)
    for lvl in ["High", "Medium", "Low"]:
        c = risk_counts.get(lvl, 0)
        targets = {"High": 55, "Medium": 55, "Low": 25}
        ok = "PASS" if c >= targets[lvl] else "FAIL (min {})".format(targets[lvl])
        print("  {:8s}: {:3d}  [{}]".format(lvl, c, ok))

    # ── 3. Average response length ───────────────────────
    section("Response length (words)")
    lengths = [len(ex["response"].split()) for ex in examples]
    avg_len = sum(lengths) / len(lengths)
    over_300 = [i for i, l in enumerate(lengths) if l > 300]
    print("  Average : {:.1f} words".format(avg_len))
    print("  Min     : {}  Max: {}".format(min(lengths), max(lengths)))
    if over_300:
        print("  [FAIL] {} responses exceed 300 words: indices {}".format(len(over_300), over_300))
    else:
        print("  All responses under 300 words [PASS]")

    # ── 4. Duplicate detection ───────────────────────────
    section("Duplicate detection (first 80 chars of response)")
    prefixes = [ex["response"][:80] for ex in examples]
    dupes = len(prefixes) - len(set(prefixes))
    if dupes > 0:
        print("  [FAIL] {} duplicate prefix(es) found".format(dupes))
        seen = set()
        for i, pre in enumerate(prefixes):
            if pre in seen:
                print("    Duplicate at index {}: {}...".format(i, pre[:60]))
            seen.add(pre)
    else:
        print("  No duplicates found [PASS]")

    # ── 5. Bullet count per example ──────────────────────
    section("Bullet count (must be exactly 4 per example)")
    bullet_issues = []
    word_issues = []
    for i, ex in enumerate(examples):
        bullets = [ln for ln in ex["response"].split("\n") if ln.strip().startswith("•")]
        if len(bullets) != 4:
            bullet_issues.append((i, len(bullets)))
        for b in bullets:
            wc = len(b.split())
            if wc > 40:
                word_issues.append((i, wc, b[:55] + "..."))

    if bullet_issues:
        print("  [FAIL] {} example(s) with wrong bullet count:".format(len(bullet_issues)))
        for idx, bc in bullet_issues[:5]:
            print("    index {}: {} bullets".format(idx, bc))
    else:
        print("  All 150 examples have exactly 4 bullets [PASS]")

    if word_issues:
        print("  [FAIL] {} bullet(s) exceed 40 words:".format(len(word_issues)))
        for idx, wc, snippet in word_issues[:5]:
            print("    index {}, {} words: {}".format(idx, wc, snippet))
    else:
        print("  All bullets within 40-word limit [PASS]")

    # ── 6. HbA1c label distribution ──────────────────────
    section("HbA1c label distribution")
    label_counts = Counter()
    for ex in examples:
        h = ex["metadata"]["hba1c"]
        label_counts[hba1c_label(h)] += 1
    for lbl in ["well controlled", "borderline controlled", "poorly controlled", "critically uncontrolled"]:
        print("  {:30s}: {}".format(lbl, label_counts.get(lbl, 0)))

    # ── 7. SHAP driver distribution ───────────────────────
    section("SHAP driver (position 1) distribution")
    driver_counts = Counter(ex["metadata"]["shap_driver_1"] for ex in examples)
    for driver, cnt in driver_counts.most_common():
        print("  {:25s}: {}".format(driver, cnt))

    # ── 8. Consecutive same-driver check ─────────────────
    section("Consecutive same first-SHAP-driver pairs")
    drivers = [ex["metadata"]["shap_driver_1"] for ex in examples]
    consec_pairs = [(i, drivers[i]) for i in range(1, len(drivers)) if drivers[i] == drivers[i - 1]]
    if consec_pairs:
        print("  [FAIL] {} consecutive pair(s) found:".format(len(consec_pairs)))
        for idx, drv in consec_pairs[:5]:
            print("    indices {}-{}: {}".format(idx - 1, idx, drv))
    else:
        print("  No consecutive same-driver pairs [PASS]")

    # ── 9. Three random sample examples ──────────────────
    print("\n" + "=" * 62)
    print("  3 RANDOM SAMPLE EXAMPLES")
    print("=" * 62)

    random.seed(None)
    samples = random.sample(examples, 3)
    for i, ex in enumerate(samples, 1):
        meta = ex["metadata"]
        print("\n--- Sample {} | Group {} | {} Risk | {} ---".format(
            i, meta["group"], meta["risk_level"], meta["diagnosis_code"]))
        # Print relevant prompt lines (skip system preamble, show patient data block)
        prompt_lines = ex["prompt"].strip().split("\n")
        print("\nPATIENT DATA:")
        for ln in prompt_lines[2:12]:
            if ln.strip():
                print("  " + ln)
        print("\nCARE PLAN:")
        for ln in ex["response"].strip().split("\n"):
            print("  " + ln)

    # ── 10. Overall verdict ───────────────────────────────
    print("\n" + "=" * 62)
    all_ok = (
        count == 150
        and not bullet_issues
        and not word_issues
        and dupes == 0
        and not over_300
        and risk_counts.get("High", 0) >= 55
        and risk_counts.get("Medium", 0) >= 55
        and risk_counts.get("Low", 0) >= 25
        and not consec_pairs
    )
    if all_ok:
        print("  OVERALL: DATASET VALID — ready for fine-tuning")
    else:
        print("  OVERALL: ISSUES DETECTED — review failures above")
    print("=" * 62)


if __name__ == "__main__":
    main()
