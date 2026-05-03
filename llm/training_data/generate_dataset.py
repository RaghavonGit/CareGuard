#!/usr/bin/env python3
"""
Synthetic fine-tuning dataset for CareGuard local LLM.
Generates 150 training examples — stdlib only, no API calls.
Python 3.10 compatible.
"""

import json
import random
from pathlib import Path

random.seed(2024)

OUTPUT_FILE = Path(__file__).parent / "care_plans.jsonl"

# ──────────────────────────────────────────────────────────
# Indian names (8 regions, 120+ unique entries)
# ──────────────────────────────────────────────────────────
NAMES_POOL = [
    # Tamil
    "Arjun Murugan", "Karthik Rajan", "Priya Subramanian", "Meena Krishnan",
    "Suresh Venkataraman", "Deepa Natarajan", "Ravi Pillai", "Asha Chandrasekaran",
    "Bala Sundaram", "Kavya Pandian", "Senthil Annamalai", "Geetha Iyer",
    "Mani Sethuraman", "Parvathi Govindarajan", "Rajendran Thiagarajan",
    "Saraswathi Narayanan", "Velu Palaniappan", "Kamalam Ramasamy",
    "Murugesan Duraisamy", "Selvi Rajagopalan",
    # Bengali
    "Anita Chatterjee", "Debashish Banerjee", "Rina Ghosh", "Sourav Mukherjee",
    "Mamata Bose", "Arunava Das", "Pallabi Roy", "Sudipta Chakraborty",
    "Biplab Sen", "Jayita Datta", "Prosenjit Sarkar", "Sharmistha Mandal",
    "Amitava Ganguly", "Dipika Hazra", "Kaushik Biswas",
    # Punjabi
    "Gurpreet Singh", "Harjinder Kaur", "Mandeep Sandhu", "Navdeep Gill",
    "Amritpal Bhatia", "Simranjit Dhaliwal", "Kulwinder Cheema",
    "Parminder Grewal", "Jaswant Sidhu", "Baljit Randhawa",
    # Gujarati
    "Dhruv Patel", "Nisha Shah", "Rajesh Mehta", "Kavita Desai",
    "Nilesh Parikh", "Hetal Modi", "Bhavesh Joshi", "Varsha Gandhi",
    "Dipak Trivedi", "Sangita Kapoor",
    # Marathi
    "Vijay Kulkarni", "Sunita Patil", "Anil Jadhav", "Madhuri Deshpande",
    "Santosh Shinde", "Rohini Gaikwad", "Pratap Bhosale", "Chhaya Pawar",
    "Narayan Dalvi", "Ashwini Mane",
    # Telugu
    "Venkat Reddy", "Lakshmi Naidu", "Krishna Rao", "Padmavathi Varma",
    "Srinivas Murthy", "Annapurna Chowdary", "Ramamurthy Babu",
    "Usha Prasad", "Rajendra Kumar", "Sailaja Ravi",
    # Kannada
    "Sunil Gowda", "Rekha Nair", "Mahesh Hegde", "Suma Rao",
    "Prasad Bhat", "Savitha Kamath", "Ganesh Shetty", "Chandrakumar Iyengar",
    "Nagaraj Swamy", "Vidya Shastri",
    # Malayalam
    "Arun Nair", "Sindhu Menon", "Unnikrishnan Pillai", "Beena George",
    "Rajiv Varma", "Sreedevi Mohan", "Shaji Thomas", "Bindhu Kurian",
    "Manu Jose", "Sujatha Nambiar",
    # Extra Tamil
    "Chitra Balakrishnan", "Durai Murugesan", "Ezhilarasi Subramaniam",
    "Ganapathy Krishnamurthy", "Hema Sundaresan", "Indra Balasubramanian",
    "Jeyarani Palaniswamy", "Kala Thiruvengadam", "Lalitha Venkatesan",
    "Maheswari Chinnaswamy", "Nandha Kumaran", "Oviya Ragunathan",
    "Palanivel Arumugam", "Revathy Somasundaram", "Thilaga Pitchaimuthu",
    "Umarani Sundarajan", "Vijayalakshmi Narayanaswamy", "Xavier Antony",
    "Yazhini Shanmugam", "Zeenath Fathima",
    # Extra Bengali
    "Rupali Sen", "Tanmoy Bhadra", "Ipsita Roy", "Sandip Dey",
    "Paramita Ghosh", "Arnab Chakraborty", "Moumita Das", "Subhash Mondal",
    "Rituparna Saha", "Krishnendu Paul",
    # Extra Gujarati/Marathi
    "Harsha Trivedi", "Meera Joshi", "Ruchi Parmar", "Suresh Solanki",
    "Bela Vyas", "Dinesh Panchal", "Falguni Desai", "Gopi Thakor",
    "Heena Patel", "Ilaben Shah",
    # Extra Punjabi/Telugu/Kannada
    "Gurdeep Walia", "Rajni Arora", "Venkatesh Naidu", "Sravanthi Rao",
    "Harish Gowda", "Kavitha Shetty",
]

random.shuffle(NAMES_POOL)


def get_name(idx):
    return NAMES_POOL[idx % len(NAMES_POOL)]


# ──────────────────────────────────────────────────────────
# Diagnosis catalog
# ──────────────────────────────────────────────────────────
DIAGNOSES = {
    "250.00": "Type 2 Diabetes Mellitus, Uncomplicated",
    "250.01": "Type 1 Diabetes Mellitus, Uncomplicated",
    "250.03": "Type 1 Diabetes Mellitus, Uncontrolled",
    "250.10": "Diabetic Ketoacidosis (Type 1)",
    "250.12": "Diabetic Ketoacidosis (Type 2)",
    "250.40": "Diabetes with Renal Manifestations",
    "250.70": "Diabetes with Peripheral Circulatory Disorders",
    "401.9":  "Essential Hypertension, Unspecified",
    "428.0":  "Congestive Heart Failure",
    "491.21": "Obstructive Chronic Bronchitis with Acute Exacerbation",
    "585.4":  "Chronic Kidney Disease, Stage 4",
    "585.5":  "Chronic Kidney Disease, Stage 5",
    "707.10": "Peripheral Ulcer / Diabetic Foot Ulcer",
}

# ──────────────────────────────────────────────────────────
# Helpers
# ──────────────────────────────────────────────────────────
def hba1c_label(val):
    if val < 6.5:
        return "well controlled"
    elif val < 8.0:
        return "borderline controlled"
    elif val < 10.0:
        return "poorly controlled"
    else:
        return "critically uncontrolled"


def discharge_str(flag):
    return "Home" if flag == 1 else "Care facility / rehabilitation"


def insulin_str(flag):
    return "Adjusted during admission" if flag == 1 else "No change during admission"


def shap_display(feature, value):
    """Return (display_name, formatted_value)."""
    if feature == "prior_admissions":
        return "Prior admissions", str(int(value))
    elif feature == "hba1c":
        return "HbA1c level", "{:.1f}%".format(float(value))
    elif feature == "medication_count":
        return "Medication count", str(int(value))
    elif feature == "length_of_stay":
        return "Length of stay", "{} days".format(int(value))
    elif feature == "num_diagnoses":
        return "Number of diagnoses", str(int(value))
    elif feature == "age":
        return "Patient age", "{} years".format(int(value))
    elif feature == "discharge_to_home":
        return "Discharge destination", "Home" if int(value) == 1 else "Facility"
    elif feature == "insulin_flag":
        return "Insulin adjustment", "adjusted"
    return feature, str(value)


def shap_values_for(drivers, p):
    mapping = {
        "prior_admissions": p["prior"],
        "hba1c":            p["hba1c"],
        "medication_count": p["meds"],
        "length_of_stay":   p["los"],
        "num_diagnoses":    p.get("num_diagnoses", 3),
        "age":              p["age"],
        "discharge_to_home":p["discharge_home"],
        "insulin_flag":     p["insulin"],
    }
    return [mapping[d] for d in drivers]


def trim40(text):
    words = text.split()
    if len(words) > 40:
        text = " ".join(words[:39]) + "."
    return text


# ──────────────────────────────────────────────────────────
# Bullet 1 — Follow-up scheduling
# Patient name is included here to guarantee first-80-char uniqueness.
# ──────────────────────────────────────────────────────────
def gen_bullet1(p):
    name  = p["name"]
    code  = p["diag_code"]
    rlvl  = p["risk_level"]
    prior = p["prior"]
    los   = p["los"]
    h     = p["hba1c"]

    if rlvl == "High":
        tfs = ["within 3 days", "within 5 days", "within 7 days"]
    elif rlvl == "Medium":
        tfs = ["within 7 days", "within 10 days", "within 14 days"]
    else:
        tfs = ["within 2 weeks", "within 3 weeks", "within 4 weeks"]
    tf = random.choice(tfs)

    if code == "428.0":
        opts = [
            "• {n}: arrange cardiology review {tf}; {pr} prior admissions and HbA1c {h:.1f}% indicate high cardiac readmission risk.",
            "• {n}: book cardiologist and ECHO {tf}; {lo}-day stay and {pr} prior admissions warrant urgent cardiac review.",
            "• {n}: schedule cardiology follow-up {tf} with weight and BP check; {pr} prior admissions flag fluid-overload risk.",
            "• {n}: cardiology outpatient clinic {tf} — HbA1c {h:.1f}% and {pr} prior admissions require early specialist input.",
        ]
    elif code in ("585.4", "585.5"):
        stg = "4" if code == "585.4" else "5"
        opts = [
            "• {n}: nephrology review and renal panel {tf}; CKD Stage {st} after {lo}-day stay needs urgent reassessment.",
            "• {n}: book nephrology clinic {tf} for urea, creatinine, and potassium check; {pr} prior admissions noted.",
            "• {n}: arrange nephrology follow-up {tf}; {pr} prior admissions and HbA1c {h:.1f}% indicate progressive renal risk.",
            "• {n}: nephrology and diabetology joint review {tf} — CKD Stage {st} with HbA1c {h:.1f}% requires close monitoring.",
        ]
        opts = [o.replace("{st}", stg) for o in opts]
    elif code == "250.40":
        opts = [
            "• {n}: nephrologist and diabetologist review {tf}; HbA1c {h:.1f}% with renal manifestations needs joint specialist input.",
            "• {n}: nephrology clinic {tf} for urine albumin:creatinine ratio; {pr} admissions indicate progressive nephropathy.",
            "• {n}: nephrology follow-up {tf}; {lo}-day admission with renal diabetes complications — HbA1c {h:.1f}% at discharge.",
            "• {n}: arrange nephrology review {tf}; HbA1c {h:.1f}% and {pr} prior admissions flag renal diabetes progression.",
        ]
    elif code in ("250.10", "250.12"):
        opts = [
            "• {n}: endocrinologist review {tf} for insulin titration post-DKA; {pr} prior admissions increases recurrence risk.",
            "• {n}: book diabetology clinic {tf}; post-DKA insulin regimen needs optimisation — HbA1c {h:.1f}% at discharge.",
            "• {n}: endocrinology follow-up {tf} with fasting glucose and ketone check; {pr} DKA admissions this year.",
            "• {n}: arrange diabetologist review {tf}; HbA1c {h:.1f}% post-DKA and {pr} prior admissions require urgent review.",
        ]
    elif code == "401.9":
        opts = [
            "• {n}: GP for BP recheck {tf}; target systolic below 130 mmHg — review antihypertensive regimen after {lo}-day stay.",
            "• {n}: outpatient diabetologist {tf} for medication and BP review; {pr} prior admissions and HbA1c {h:.1f}% noted.",
            "• {n}: schedule GP review {tf} for HbA1c recheck and BP monitoring after {lo} days in hospital.",
            "• {n}: GP and blood pressure clinic {tf}; HbA1c {h:.1f}% with {pr} prior admissions needs medication reassessment.",
        ]
    elif code == "491.21":
        opts = [
            "• {n}: pulmonologist review {tf}; COPD exacerbation after {lo}-day admission — spirometry reassessment required.",
            "• {n}: respiratory outpatient clinic {tf}; {pr} prior COPD admissions indicate inhaler regimen needs review.",
            "• {n}: pulmonologist and peak-flow check {tf}; HbA1c {h:.1f}% and COPD after {lo} days require dual review.",
            "• {n}: arrange pulmonology follow-up {tf}; {pr} prior admissions and {lo}-day LOS flag high COPD readmission risk.",
        ]
    elif code in ("250.70", "707.10"):
        opts = [
            "• {n}: vascular surgeon and wound care clinic {tf}; HbA1c {h:.1f}% impairs healing — Doppler assessment needed.",
            "• {n}: book podiatrist and vascular review {tf}; diabetic foot ulcer after {lo} days needs wound progress assessment.",
            "• {n}: wound care specialist {tf} with vascular Doppler; {pr} prior admissions for foot complications noted.",
            "• {n}: arrange vascular surgery clinic {tf}; HbA1c {h:.1f}% and {pr} prior admissions flag wound-healing risk.",
        ]
    elif code in ("250.01", "250.03"):
        opts = [
            "• {n}: endocrinologist review {tf} for insulin:carbohydrate ratio adjustment; {pr} prior T1DM admissions noted.",
            "• {n}: diabetology clinic {tf}; T1DM insulin regimen reassessment — HbA1c {h:.1f}% after {lo}-day stay.",
            "• {n}: endocrinology follow-up {tf} with CGM data review; {pr} admissions indicate suboptimal T1DM control.",
            "• {n}: arrange T1DM specialist review {tf}; HbA1c {h:.1f}% and {pr} prior admissions require insulin optimisation.",
        ]
    else:
        opts = [
            "• {n}: diabetologist review {tf} with HbA1c recheck; {pr} prior admissions warrant close post-discharge monitoring.",
            "• {n}: outpatient diabetology clinic {tf}; HbA1c {h:.1f}% after {lo}-day admission flags glycaemic reassessment need.",
            "• {n}: GP for diabetes review {tf}; confirm glycaemic targets and medication adherence — {pr} prior admissions noted.",
            "• {n}: book diabetologist {tf} for HbA1c recheck and medication review after {lo}-day admission.",
        ]

    tpl = random.choice(opts)
    bullet = tpl.format(n=name, tf=tf, pr=prior, lo=los, h=h)
    return trim40(bullet)


# ──────────────────────────────────────────────────────────
# Bullet 2 — Glycaemic / medication management
# ──────────────────────────────────────────────────────────
def gen_bullet2(p):
    h     = p["hba1c"]
    label = hba1c_label(h)
    meds  = p["meds"]
    ins   = p["insulin"]

    if ins == 1:
        ia = "continue adjusted insulin regimen as prescribed"
        ib = "adjusted insulin regimen must continue post-discharge"
        ic = "maintain adjusted insulin dose and monitor fasting glucose daily"
    else:
        ia = "maintain current oral regimen without dose changes"
        ib = "keep current oral diabetes regimen unchanged"
        ic = "continue oral medications — do not adjust doses without diabetologist advice"

    opts = [
        "• HbA1c {h:.1f}% ({lb}): {ia}; ensure all {m} discharge medications dispensed with a written dose schedule.",
        "• With HbA1c {h:.1f}% ({lb}), {ib} and reconcile all {m} discharge medications before patient leaves ward.",
        "• Pharmacist to verify all {m} discharge medications; HbA1c {h:.1f}% ({lb}) — {ic}.",
        "• Confirm {m} medications dispensed and patient can name each one; HbA1c {h:.1f}% ({lb}) requires {ia}.",
        "• HbA1c {h:.1f}% ({lb}): {ic}; provide {m} medications with written dosing instructions and next-fill date.",
        "• Reconcile all {m} discharge medications with patient; HbA1c {h:.1f}% ({lb}) — {ib}.",
    ]

    tpl = random.choice(opts)
    bullet = tpl.format(h=h, lb=label, m=meds, ia=ia, ib=ib, ic=ic)
    return trim40(bullet)


# ──────────────────────────────────────────────────────────
# Bullet 3 — Patient education / self-management
# ──────────────────────────────────────────────────────────
EDU = {
    "428.0": [
        "weigh daily; if weight rises >2 kg in 2 days, call the ward before adjusting any medication.",
        "limit fluid to 1.5 L/day and restrict salt; record daily weight in a diary for cardiology visit.",
        "elevate legs when seated; monitor ankle swelling daily and report any sudden overnight increase.",
        "no added salt in cooking; demonstrate daily weight chart to patient and one family member.",
    ],
    "585.4": [
        "avoid potassium-rich foods — bananas, potatoes, tomatoes; monitor urine output and report if below 400 mL/day.",
        "no NSAIDs or herbal medicines without nephrology approval; keep daily fluid intake log.",
        "follow protein-restricted diet (0.8 g/kg/day); avoid high-potassium snacks; check new tablets with nephrologist first.",
        "take phosphate binders with meals; avoid tinned food high in salt which worsens renal hypertension.",
    ],
    "585.5": [
        "avoid potassium-rich foods and NSAIDs; monitor urine output daily — report to ward if below 400 mL in 24 hours.",
        "no OTC painkillers without nephrology clearance; protein restricted to 0.8 g/kg/day; attend renal dietician.",
        "keep fluid intake log; skip herbal supplements entirely; check any new medication with nephrologist before starting.",
        "take all renal medications at fixed times; avoid dehydration — sip water evenly through the day unless fluid-restricted.",
    ],
    "250.40": [
        "avoid NSAIDs and OTC supplements; monitor urine output; follow low-potassium diet as advised by nephrology team.",
        "keep a fluid intake log; avoid salty or tinned foods; check any new medication with nephrologist before taking.",
        "follow renal diabetic diet; restrict protein to 0.8 g/kg/day; no herbal remedies without specialist clearance.",
        "limit potassium intake and monitor urine colour daily; report any foam in urine to nephrology team immediately.",
    ],
    "250.10": [
        "never skip insulin even when not eating; check blood glucose every 4 hours if unwell; test ketones if glucose exceeds 250 mg/dL.",
        "follow sick-day rules: continue insulin during illness, drink clear fluids, check glucose every 3 hours.",
        "carry medical alert card identifying as insulin-dependent; demonstrate injection technique and site rotation before discharge.",
        "teach sick-day protocol: never stop insulin when unwell; sip 200 mL water per hour; call ward if vomiting starts.",
    ],
    "250.12": [
        "never skip insulin doses; check blood glucose every 4 hours if feeling unwell; test ketones if glucose above 250 mg/dL.",
        "sick-day protocol: do not stop insulin during illness; sip clear fluids; call ward if vomiting begins.",
        "demonstrate insulin injection technique and site rotation; carry glucose tablets at all times.",
        "follow sick-day rules; check blood glucose before each meal; never fast without informing diabetologist.",
    ],
    "250.70": [
        "inspect both feet daily using a mirror for the sole; report any new redness, sores, or blistering immediately.",
        "wear prescribed diabetic shoes only; never walk barefoot indoors; change dressings as instructed and keep foot dry.",
        "attend wound care clinic as scheduled; inspect inside of shoes for stones before wearing; use seamless cotton socks.",
        "keep wound elevated above heart level when sitting; do not soak foot; change dressings at same time each day.",
    ],
    "707.10": [
        "change wound dressings daily as instructed; keep foot elevated above heart level when sitting; never soak foot in water.",
        "inspect wound daily; report any spreading redness, new discharge, or wound odour before the next clinic visit.",
        "keep wound dry and covered; report any bleeding through dressing immediately to the wound care nurse.",
        "wear prescribed offloading footwear at all times; document wound size in a photo diary for wound care team.",
    ],
    "401.9": [
        "take BP tablets at the same time every day; measure BP twice weekly at home and record in a diary for GP.",
        "low-salt diet and 20–30 minutes walking daily; if two home readings exceed 160/100, call GP before next visit.",
        "never skip antihypertensive doses; replace salty snacks with fresh fruit; share BP diary at every GP visit.",
        "monitor BP every 3 days; aim for readings below 130/80; log all readings to show at outpatient review.",
    ],
    "491.21": [
        "correct inhaler technique: exhale fully, slow deep inhale, hold 10 seconds; use reliever before preventer.",
        "avoid smoke, dust, and cold air; practise pursed-lip breathing for 5 minutes twice daily to ease breathlessness.",
        "never stop preventer inhaler even when feeling well; annual flu vaccination reduces COPD hospital admissions.",
        "keep rescue inhaler within arm's reach at all times; avoid cooking fumes and strong cleaning chemicals at home.",
    ],
    "250.00": [
        "test blood glucose twice daily — fasting and 2 hours after main meal — and record in logbook.",
        "avoid white rice, sweets, and fruit juice; replace with whole grains and lentils; walk 30 minutes after meals.",
        "take all medications at fixed times; carry diabetes identity card; do not fast without informing diabetologist.",
        "check blood glucose before breakfast daily; bring logbook readings to every follow-up appointment for review.",
    ],
    "250.01": [
        "carry 4–6 glucose tablets always; take 15 g fast carbohydrate if glucose falls below 70 mg/dL; recheck in 15 minutes.",
        "demonstrate insulin injection site rotation; never omit basal insulin; keep glucagon kit at home for family use.",
        "inform family about hypoglycaemia signs — sweating, shaking, confusion — and teach glucagon administration.",
        "calculate insulin:carbohydrate ratio with endocrinologist; never skip a meal after an insulin injection.",
    ],
    "250.03": [
        "never skip insulin; carry glucose tablets at all times; test fasting glucose every morning and log results.",
        "sick-day rules: do not stop insulin when unwell; monitor glucose every 3 hours; sip fluids if vomiting.",
        "carry medical alert bracelet; keep glucagon kit at home; ensure at least one family member can administer it.",
        "demonstrate insulin pen technique before discharge; rotate injection sites to prevent skin thickening.",
    ],
}


def gen_bullet3(p):
    code  = p["diag_code"]
    h     = p["hba1c"]
    lb    = hba1c_label(h)
    meds  = p["meds"]

    edu_list = EDU.get(code, EDU["250.00"])
    edu_text = random.choice(edu_list)

    prefixes = [
        "With HbA1c {h:.1f}% ({lb}) and {m} medications on discharge, instruct patient: ".format(h=h, lb=lb, m=meds),
        "Given HbA1c {h:.1f}% ({lb}), educate patient before leaving ward: ".format(h=h, lb=lb),
        "Patient discharge education (HbA1c {h:.1f}%, {m} medications): ".format(h=h, m=meds),
        "Nurse to counsel patient — HbA1c {h:.1f}% ({lb}), {m} medications: ".format(h=h, lb=lb, m=meds),
    ]
    prefix = random.choice(prefixes)
    bullet = "• " + prefix + edu_text
    return trim40(bullet)


# ──────────────────────────────────────────────────────────
# Bullet 4 — Alert / escalation criteria (≥2 specific symptoms)
# ──────────────────────────────────────────────────────────
ESC = {
    "428.0": [
        "• Return to ED immediately if: sudden weight gain >2 kg overnight, breathlessness at rest, or coughing up frothy pink sputum.",
        "• Seek emergency care for: inability to lie flat due to breathlessness, severe ankle swelling, or chest pain lasting >5 minutes.",
        "• Go to ED if: SpO2 drops below 90% on home oximeter, confusion sets in, or BP falls below 90/60 mmHg suddenly.",
        "• Return to hospital for: breathlessness preventing speech in full sentences, or rapid fluid accumulation in legs overnight.",
    ],
    "585.4": [
        "• Return to ED if: urine output drops below 400 mL/day, severe muscle weakness, or vomiting prevents oral intake for 6 hours.",
        "• Seek emergency care for: sudden severe flank pain, blood in urine, or face and leg swelling worsening rapidly.",
        "• Go to ED if: no urine passed for 12 hours, confusion develops, or breathlessness combined with worsening leg swelling.",
        "• Return to hospital for: confusion with decreased urine output, or irregular heartbeat — may indicate high potassium.",
    ],
    "585.5": [
        "• Return to ED if: urine output stops or drops below 200 mL/day, confusion develops, or severe leg or face swelling.",
        "• Seek emergency care for: irregular heartbeat, extreme muscle weakness, or breathlessness at rest — fluid overload signs.",
        "• Go to ED immediately if: patient becomes confused, passes no urine in 12 hours, or develops severe breathlessness.",
        "• Return to hospital for: sudden extreme fatigue with no urine output, or confusion — CKD Stage 5 emergency risk.",
    ],
    "250.40": [
        "• Return to ED if: urine output drops below 400 mL/day, severe leg swelling, or vomiting prevents fluid intake for 6 hours.",
        "• Seek emergency care for: sudden confusion, blood in urine, or breathlessness combined with ankle swelling.",
        "• Go to ED if: no urine in 12 hours, severe flank pain, or confusion — signs of acute kidney injury.",
        "• Return to hospital for: foam in urine with reduced urine output, or sudden swelling of face and hands.",
    ],
    "250.10": [
        "• Return to ED if: blood glucose stays above 300 mg/dL despite insulin, or vomiting prevents fluid intake for 2 hours.",
        "• Seek emergency care for: fruity breath, severe abdominal pain, rapid breathing, or confusion — DKA warning signs.",
        "• Go to ED immediately if: ketones positive with glucose above 250 mg/dL, or patient becomes drowsy and cannot be roused.",
        "• Return to hospital if: glucose does not fall below 200 mg/dL within 4 hours of full insulin dose, or severe vomiting.",
    ],
    "250.12": [
        "• Return to ED if: blood glucose above 300 mg/dL despite insulin dose, or vomiting for more than 2 hours.",
        "• Seek emergency care for: fruity-smelling breath, severe abdominal pain, rapid breathing, or sudden confusion.",
        "• Go to ED immediately if: urine ketones positive with glucose above 250 mg/dL, or patient becomes confused.",
        "• Return to hospital if: glucose unresponsive to insulin after 4 hours, or severe dehydration with vomiting.",
    ],
    "250.70": [
        "• Return to ED if: wound shows spreading redness beyond the edge, foul-smelling discharge, or fever above 38°C.",
        "• Seek emergency care for: sudden severe foot pain, wound turns black or blue, or foot becomes cold and pulseless.",
        "• Go to ED if: red streaking spreads above the ankle from wound, or patient develops fever above 38.5°C with rigors.",
        "• Return to hospital for: wound bleeding uncontrollably, foot numbness spreading, or severe uncontrolled pain.",
    ],
    "707.10": [
        "• Return to ED if: wound bleeds through dressing, spreading redness appears above the ankle, or fever above 38°C.",
        "• Seek emergency care for: foot becomes cold and pulseless, wound turns dark, or severe uncontrolled pain at rest.",
        "• Go to ED immediately if: red streaking spreads up the leg from wound, or patient develops high fever with shaking chills.",
        "• Return to hospital for: wound size increasing despite daily dressings, or foot becomes discoloured within 24 hours.",
    ],
    "401.9": [
        "• Return to ED if: BP reads above 180/110 mmHg on two consecutive home readings, or sudden severe headache unlike previous ones.",
        "• Seek emergency care for: sudden confusion, one-sided weakness or numbness, slurred speech — stroke warning signs.",
        "• Go to ED if: chest pain alongside very high BP, or vision suddenly blurs — hypertensive emergency needs IV treatment.",
        "• Return to hospital for: BP above 180/110 mmHg with headache or confusion; do not take extra tablets — call emergency services.",
    ],
    "491.21": [
        "• Return to ED if: breathlessness too severe to speak in sentences, SpO2 below 88%, or rescue inhaler gives no relief.",
        "• Seek emergency care for: lips or fingernails turning blue, confusion, or fever above 38.5°C with green sputum.",
        "• Go to ED if: unable to walk 5 metres without extreme breathlessness, or rapid breathing uncontrolled by inhaler.",
        "• Return to hospital for: worsening breathlessness at rest or at night, or inability to speak in short sentences.",
    ],
    "250.00": [
        "• Return to ED if: blood glucose stays above 300 mg/dL on two readings, or falls below 70 mg/dL without recovery.",
        "• Seek emergency care for: chest pain, persistent vomiting for more than 6 hours, sudden confusion, or extreme weakness.",
        "• Go to ED immediately if: blood glucose unresponsive to oral medication, or fever above 38.5°C with rigors.",
        "• Return to hospital for: blood glucose above 250 mg/dL on two morning readings, or sudden vision loss or confusion.",
    ],
    "250.01": [
        "• Return to ED if: blood glucose below 54 mg/dL not responding to 15 g glucose, or nausea prevents oral intake.",
        "• Seek emergency care for: unconsciousness from hypoglycaemia, glucose above 300 mg/dL with positive ketones.",
        "• Go to ED if: glucagon injection fails to raise glucose in 15 minutes, or patient becomes confused and cannot swallow.",
        "• Return to hospital for: severe hypoglycaemia with confusion, or glucose above 300 mg/dL with fruity breath.",
    ],
    "250.03": [
        "• Return to ED if: glucose below 54 mg/dL after two glucose treatments, or ketones positive with glucose above 250 mg/dL.",
        "• Seek emergency care for: fruity breath with abdominal pain, loss of consciousness, or rapid laboured breathing.",
        "• Go to ED immediately if: severe hypoglycaemia with confusion and inability to swallow, or glucose unresponsive to insulin.",
        "• Return to hospital for: blood glucose not stabilising above 80 mg/dL after oral glucose, or severe vomiting.",
    ],
}


def gen_bullet4(p):
    code = p["diag_code"]
    opts = ESC.get(code, ESC["250.00"])
    bullet = random.choice(opts)
    return trim40(bullet)


# ──────────────────────────────────────────────────────────
# Prompt template (exact match to spec)
# ──────────────────────────────────────────────────────────
PROMPT_TMPL = (
    "You are a clinical decision support assistant helping ward nurses\n"
    "plan discharge care for diabetic inpatients in India.\n\n"
    "Patient: {name}\n"
    "Age: {age} | Primary Diagnosis: {diagnosis_name} ({diagnosis_code})\n"
    "Risk Level: {risk_level} ({probability}%)\n"
    "Length of Stay: {los} days | Prior Admissions: {prior_admissions}\n"
    "Medications: {medication_count} | Discharge: {discharge_dest}\n"
    "HbA1c: {hba1c} ({hba1c_label}) | Insulin: {insulin_status}\n\n"
    "Top factors driving this prediction:\n"
    "1. {shap1_name} ({shap1_value}) — {shap1_direction} readmission risk\n"
    "2. {shap2_name} ({shap2_value}) — {shap2_direction} readmission risk\n"
    "3. {shap3_name} ({shap3_value}) — {shap3_direction} readmission risk\n\n"
    "Generate exactly 4 discharge care plan bullets for the ward nurse.\n"
    "Rules:\n"
    "- Each bullet must reference at least one specific patient data point\n"
    "- Each bullet must address a different clinical concern\n"
    "- Use plain English a nurse can act on immediately\n"
    "- No generic advice — everything must be specific to this patient\n"
    "- Reference {name} by name at least once\n"
    "- Maximum 40 words per bullet\n\n"
    "Bullets must cover these 4 domains in order:\n"
    "1. Follow-up scheduling with specific timeframe and specialist\n"
    "2. Glycaemic or medication management referencing actual HbA1c/meds\n"
    "3. Patient self-management education for home\n"
    "4. Escalation criteria — at least 2 specific symptoms to return to ED\n\n"
    "Write only the 4 bullet points. No preamble. No summary sentence."
)


def build_prompt(p):
    d1, v1 = shap_display(p["shap_drivers"][0], p["shap_values"][0])
    d2, v2 = shap_display(p["shap_drivers"][1], p["shap_values"][1])
    d3, v3 = shap_display(p["shap_drivers"][2], p["shap_values"][2])
    return PROMPT_TMPL.format(
        name=p["name"],
        age=p["age"],
        diagnosis_name=DIAGNOSES[p["diag_code"]],
        diagnosis_code=p["diag_code"],
        risk_level=p["risk_level"],
        probability=p["probability"],
        los=p["los"],
        prior_admissions=p["prior"],
        medication_count=p["meds"],
        hba1c="{:.1f}%".format(p["hba1c"]),
        hba1c_label=hba1c_label(p["hba1c"]),
        discharge_dest=discharge_str(p["discharge_home"]),
        insulin_status=insulin_str(p["insulin"]),
        shap1_name=d1, shap1_value=v1, shap1_direction=p["shap_dirs"][0],
        shap2_name=d2, shap2_value=v2, shap2_direction=p["shap_dirs"][1],
        shap3_name=d3, shap3_value=v3, shap3_direction=p["shap_dirs"][2],
    )


def build_response(p):
    return "\n".join([
        gen_bullet1(p),
        gen_bullet2(p),
        gen_bullet3(p),
        gen_bullet4(p),
    ])


# ──────────────────────────────────────────────────────────
# Profile builders
# ──────────────────────────────────────────────────────────
def make_profile(name, group, risk_level, age, diag_code, los, prior, meds,
                 hba1c, discharge_home, insulin, probability,
                 shap_drivers, shap_dirs, num_diag=3):
    p = {
        "name": name, "group": group, "risk_level": risk_level,
        "age": age, "diag_code": diag_code, "los": los, "prior": prior,
        "meds": meds, "hba1c": hba1c, "discharge_home": discharge_home,
        "insulin": insulin, "probability": probability,
        "shap_drivers": shap_drivers, "shap_dirs": shap_dirs,
        "num_diagnoses": num_diag,
    }
    p["shap_values"] = shap_values_for(shap_drivers, p)
    return p


def profile_A1(name, _idx):
    return make_profile(
        name, "A1", "High",
        age=random.randint(65, 82),
        diag_code=random.choice(["250.40", "428.0"]),
        los=random.randint(8, 14),
        prior=random.randint(3, 6),
        meds=random.randint(12, 20),
        hba1c=round(random.uniform(8.5, 11.0), 1),
        discharge_home=random.choice([0, 1]),
        insulin=1,
        probability=round(random.uniform(72, 95), 1),
        shap_drivers=["prior_admissions", "medication_count", "hba1c"],
        shap_dirs=["increases", "increases", "increases"],
        num_diag=random.randint(4, 7),
    )


def profile_A2(name, _idx):
    return make_profile(
        name, "A2", "High",
        age=random.randint(55, 75),
        diag_code=random.choice(["250.40", "585.4", "585.5"]),
        los=random.randint(7, 12),
        prior=random.randint(2, 5),
        meds=random.randint(10, 18),
        hba1c=round(random.uniform(7.5, 10.0), 1),
        discharge_home=0,
        insulin=1,
        probability=round(random.uniform(68, 92), 1),
        shap_drivers=["prior_admissions", "hba1c", "num_diagnoses"],
        shap_dirs=["increases", "increases", "increases"],
        num_diag=random.randint(3, 6),
    )


def profile_A3(name, _idx):
    return make_profile(
        name, "A3", "High",
        age=random.randint(22, 55),
        diag_code=random.choice(["250.10", "250.12"]),
        los=random.randint(5, 10),
        prior=random.randint(1, 4),
        meds=random.randint(6, 14),
        hba1c=round(random.uniform(10.0, 14.0), 1),
        discharge_home=1,
        insulin=1,
        probability=round(random.uniform(65, 90), 1),
        shap_drivers=["hba1c", "prior_admissions", "length_of_stay"],
        shap_dirs=["increases", "increases", "increases"],
        num_diag=random.randint(2, 4),
    )


def profile_B1(name, _idx):
    return make_profile(
        name, "B1", "Medium",
        age=random.randint(48, 65),
        diag_code=random.choice(["250.00", "401.9"]),
        los=random.randint(4, 7),
        prior=random.randint(1, 3),
        meds=random.randint(6, 12),
        hba1c=round(random.uniform(7.0, 9.0), 1),
        discharge_home=1,
        insulin=random.choice([0, 1]),
        probability=round(random.uniform(40, 65), 1),
        shap_drivers=["hba1c", "medication_count", "age"],
        shap_dirs=["increases", "increases", "increases"],
        num_diag=random.randint(2, 4),
    )


def profile_B2(name, _idx):
    return make_profile(
        name, "B2", "Medium",
        age=random.randint(55, 72),
        diag_code=random.choice(["250.00", "491.21"]),
        los=random.randint(5, 9),
        prior=random.randint(1, 3),
        meds=random.randint(8, 14),
        hba1c=round(random.uniform(6.5, 8.5), 1),
        discharge_home=random.choice([0, 1]),
        insulin=0,
        probability=round(random.uniform(38, 62), 1),
        shap_drivers=["num_diagnoses", "length_of_stay", "prior_admissions"],
        shap_dirs=["increases", "increases", "increases"],
        num_diag=random.randint(2, 5),
    )


def profile_B3(name, _idx):
    return make_profile(
        name, "B3", "Medium",
        age=random.randint(50, 70),
        diag_code=random.choice(["250.70", "707.10"]),
        los=random.randint(5, 10),
        prior=random.randint(1, 3),
        meds=random.randint(8, 15),
        hba1c=round(random.uniform(7.5, 10.0), 1),
        discharge_home=1,
        insulin=1,
        probability=round(random.uniform(42, 65), 1),
        shap_drivers=["hba1c", "discharge_to_home", "medication_count"],
        shap_dirs=["increases", "increases", "increases"],
        num_diag=random.randint(2, 4),
    )


def profile_C1(name, _idx):
    return make_profile(
        name, "C1", "Low",
        age=random.randint(30, 55),
        diag_code="250.00",
        los=random.randint(2, 4),
        prior=random.randint(0, 1),
        meds=random.randint(3, 7),
        hba1c=round(random.uniform(5.5, 7.0), 1),
        discharge_home=1,
        insulin=0,
        probability=round(random.uniform(12, 35), 1),
        shap_drivers=["age", "length_of_stay", "medication_count"],
        shap_dirs=["increases", "increases", "increases"],
        num_diag=random.randint(1, 2),
    )


def profile_C2(name, _idx):
    return make_profile(
        name, "C2", "Low",
        age=random.randint(18, 35),
        diag_code=random.choice(["250.01", "250.03"]),
        los=random.randint(2, 5),
        prior=random.randint(0, 2),
        meds=random.randint(3, 8),
        hba1c=round(random.uniform(6.0, 8.0), 1),
        discharge_home=1,
        insulin=1,
        probability=round(random.uniform(15, 38), 1),
        shap_drivers=["age", "hba1c", "insulin_flag"],
        shap_dirs=["increases", "increases", "increases"],
        num_diag=random.randint(1, 2),
    )


# ──────────────────────────────────────────────────────────
# Consecutive-driver fix-up
# ──────────────────────────────────────────────────────────
def fix_consecutive_drivers(profiles):
    for _ in range(500):
        changed = False
        for i in range(1, len(profiles)):
            if profiles[i]["shap_drivers"][0] == profiles[i - 1]["shap_drivers"][0]:
                for j in range(i + 1, len(profiles)):
                    if profiles[j]["shap_drivers"][0] != profiles[i - 1]["shap_drivers"][0]:
                        profiles[i], profiles[j] = profiles[j], profiles[i]
                        changed = True
                        break
        if not changed:
            break
    return profiles


# ──────────────────────────────────────────────────────────
# Generation
# ──────────────────────────────────────────────────────────
def generate_all():
    name_idx = [0]

    def next_name():
        n = get_name(name_idx[0])
        name_idx[0] += 1
        return n

    profiles = []
    for i in range(20): profiles.append(profile_A1(next_name(), i))
    for i in range(20): profiles.append(profile_A2(next_name(), i))
    for i in range(20): profiles.append(profile_A3(next_name(), i))
    for i in range(20): profiles.append(profile_B1(next_name(), i))
    for i in range(20): profiles.append(profile_B2(next_name(), i))
    for i in range(20): profiles.append(profile_B3(next_name(), i))
    for i in range(15): profiles.append(profile_C1(next_name(), i))
    for i in range(15): profiles.append(profile_C2(next_name(), i))

    random.shuffle(profiles)
    profiles = fix_consecutive_drivers(profiles)

    examples = []
    for p in profiles:
        examples.append({
            "prompt": build_prompt(p),
            "response": build_response(p),
            "metadata": {
                "group": p["group"],
                "risk_level": p["risk_level"],
                "diagnosis_code": p["diag_code"],
                "hba1c": p["hba1c"],
                "shap_driver_1": p["shap_drivers"][0],
            },
        })
    return examples


# ──────────────────────────────────────────────────────────
# Validation + save
# ──────────────────────────────────────────────────────────
def validate_and_save(examples):
    errors = []

    if len(examples) != 150:
        errors.append("Total count: {} (expected 150)".format(len(examples)))

    bullet_fails = []
    word_fails = []
    for i, ex in enumerate(examples):
        bullets = [ln for ln in ex["response"].split("\n") if ln.strip().startswith("•")]
        if len(bullets) != 4:
            bullet_fails.append((i, len(bullets)))
        for b in bullets:
            wc = len(b.split())
            if wc > 40:
                word_fails.append((i, wc))

    if bullet_fails:
        errors.append("Examples with != 4 bullets: {}".format(bullet_fails))
    if word_fails:
        errors.append("Bullets exceeding 40 words: {} instances".format(len(word_fails)))

    prefixes = [ex["response"][:80] for ex in examples]
    dupes = len(prefixes) - len(set(prefixes))
    if dupes > 0:
        errors.append("Duplicate responses (first 80 chars): {}".format(dupes))

    long_resp = [(i, len(ex["response"].split()))
                 for i, ex in enumerate(examples)
                 if len(ex["response"].split()) > 300]
    if long_resp:
        errors.append("Responses exceeding 300 words: {}".format(long_resp))

    counts = {"High": 0, "Medium": 0, "Low": 0}
    for ex in examples:
        counts[ex["metadata"]["risk_level"]] += 1
    if counts["High"] < 55:
        errors.append("High risk count {} < 55".format(counts["High"]))
    if counts["Medium"] < 55:
        errors.append("Medium risk count {} < 55".format(counts["Medium"]))
    if counts["Low"] < 25:
        errors.append("Low risk count {} < 25".format(counts["Low"]))

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        for ex in examples:
            f.write(json.dumps(ex, ensure_ascii=False) + "\n")

    if errors:
        print("VALIDATION FAILED:")
        for e in errors:
            print("  x {}".format(e))
    else:
        print("VALIDATION PASSED — 150 examples saved to care_plans.jsonl")
        print("  High: {} | Medium: {} | Low: {}".format(
            counts["High"], counts["Medium"], counts["Low"]))

    return len(errors) == 0


if __name__ == "__main__":
    print("Generating 150 training examples...")
    examples = generate_all()
    print("Generated {} examples. Running validation...".format(len(examples)))
    validate_and_save(examples)
