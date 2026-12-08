"""Idempotent openFDA drug label ingestion script with --seed-demo offline dataset.

Usage:
  python scripts/ingest_openfda.py --limit 100
  python scripts/ingest_openfda.py --seed-demo
"""

import argparse
from datetime import datetime, timezone
import sys
import time
from pathlib import Path

import httpx
from sqlalchemy.orm import Session

# Allow running as `python scripts/ingest_openfda.py` from backend/
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.config import get_settings  # noqa: E402
from app.core.safety import strip_dosing_instructions  # noqa: E402
from app.db.base import Base  # noqa: E402
from app.db.models import Drug, LabelSection, SectionType  # noqa: E402
from app.db.session import SessionLocal, engine  # noqa: E402

OPENFDA_LABEL_ENDPOINT = "https://api.fda.gov/drug/label.json"

DEMO_DRUGS: list[dict] = [
    {
        "source_id": "demo-acetaminophen",
        "generic_name": "Acetaminophen",
        "brand_names": ["Tylenol", "Panadol", "Crocin", "Dolo"],
        "sections": {
            "indications": "Temporarily relieves minor aches and pains due to headache, muscular aches, backache, minor pain of arthritis, toothache, and temporarily reduces fever.",
            "warnings": "Liver warning: This product contains acetaminophen. Severe liver damage may occur if combined with other acetaminophen-containing products or 3 or more alcoholic drinks every day.",
            "contraindications": "Hypersensitivity to acetaminophen or any inactive ingredient.",
            "adverse_reactions": "Rare skin reactions including Stevens-Johnson syndrome, rash, and nausea.",
            "drug_interactions": "Chronic heavy alcohol use increases hepatotoxicity risk. Concomitant use with warfarin may enhance the anticoagulant effect and increase INR.",
        },
    },
    {
        "source_id": "demo-ibuprofen",
        "generic_name": "Ibuprofen",
        "brand_names": ["Advil", "Motrin", "Brufen", "Nurofen"],
        "sections": {
            "indications": "Nonsteroidal anti-inflammatory drug (NSAID) for temporary relief of minor aches, pain, inflammation, and fever.",
            "warnings": "NSAIDs cause an increased risk of serious cardiovascular thrombotic events and serious gastrointestinal bleeding, ulceration, and perforation.",
            "contraindications": "History of asthma, urticaria, or allergic-type reactions after taking aspirin or other NSAIDs. Contraindicated in the setting of CABG surgery.",
            "adverse_reactions": "Gastrointestinal upset, heartburn, nausea, dizziness, fluid retention, and elevated blood pressure.",
            "drug_interactions": "Concurrent use with warfarin or other anticoagulants increases risk of serious GI bleeding. Co-administration with aspirin may reduce the cardioprotective antiplatelet effect of low-dose aspirin. NSAIDs may diminish the antihypertensive effect of lisinopril, losartan, and furosemide, and increase lithium or methotrexate toxicity.",
        },
    },
    {
        "source_id": "demo-aspirin",
        "generic_name": "Aspirin",
        "brand_names": ["Bayer Aspirin", "Ecotrin", "Disprin", "Ecosprin"],
        "sections": {
            "indications": "Salicylate analgesic, antipyretic, anti-inflammatory, and antiplatelet agent.",
            "warnings": "Reye's syndrome warning in children and teenagers recovering from viral illness. Stomach bleeding warning in patients with ulcer history or anticoagulant use.",
            "contraindications": "Known allergy to salicylates or NSAIDs; syndrome of asthma, rhinitis, and nasal polyps.",
            "adverse_reactions": "Dyspepsia, gastrointestinal bleeding, tinnitus at high levels, and bruising.",
            "drug_interactions": "Concomitant use with warfarin or clopidogrel increases bleeding risk. Ibuprofen can interfere with the antiplatelet effect of aspirin. Concurrent use with fluoxetine or sertraline (SSRIs) may increase upper gastrointestinal bleeding risk.",
        },
    },
    {
        "source_id": "demo-warfarin",
        "generic_name": "Warfarin",
        "brand_names": ["Coumadin", "Jantoven"],
        "sections": {
            "indications": "Vitamin K antagonist anticoagulant indicated for prophylaxis and treatment of venous thrombosis, pulmonary embolism, and thromboembolic complications.",
            "warnings": "Major or fatal bleeding can occur. Regular INR monitoring is required.",
            "contraindications": "Pregnancy (except in mechanical heart valves), hemorrhagic tendencies, active bleeding, or recent CNS/eye surgery.",
            "adverse_reactions": "Fatal and nonfatal hemorrhage from any tissue or organ, skin necrosis, purple toes syndrome.",
            "drug_interactions": "Aspirin, ibuprofen, clopidogrel, and other NSAIDs markedly increase bleeding risk. Amiodarone, ciprofloxacin, azithromycin, fluoxetine, omeprazole, and acetaminophen can potentiate anticoagulant effect and elevate INR.",
        },
    },
    {
        "source_id": "demo-metformin",
        "generic_name": "Metformin",
        "brand_names": ["Glucophage", "Fortamet", "Glycomet"],
        "sections": {
            "indications": "Biguanide antihyperglycemic agent indicated as an adjunct to diet and exercise to improve glycemic control in adults with type 2 diabetes mellitus.",
            "warnings": "Lactic acidosis is a rare but serious metabolic complication that can occur due to metformin accumulation, especially in renal impairment.",
            "contraindications": "Severe renal impairment (eGFR below 30 mL/min/1.73 m2), acute or chronic metabolic acidosis, including diabetic ketoacidosis.",
            "adverse_reactions": "Diarrhea, nausea, vomiting, flatulence, abdominal discomfort, and vitamin B12 deficiency with long-term use.",
            "drug_interactions": "Carbonic anhydrase inhibitors, cimetidine, and dolutegravir can increase metformin exposure. Alcohol potentiates the effect of metformin on lactate metabolism. Prednisone and other corticosteroids may antagonize blood-glucose-lowering effects.",
        },
    },
    {
        "source_id": "demo-lisinopril",
        "generic_name": "Lisinopril",
        "brand_names": ["Prinivil", "Zestril"],
        "sections": {
            "indications": "ACE inhibitor indicated for treatment of hypertension, heart failure, and reduction of mortality after acute myocardial infarction.",
            "warnings": "Fetal toxicity warning: discontinue as soon as pregnancy is detected. Angioedema of the face, extremities, lips, tongue, or glottis may occur.",
            "contraindications": "History of angioedema related to previous ACE inhibitor treatment; concomitant use with sacubitril/valsartan or aliskiren in patients with diabetes.",
            "adverse_reactions": "Dry persistent cough, dizziness, headache, hypotension, and hyperkalemia.",
            "drug_interactions": "Co-administration with ibuprofen or other NSAIDs may deteriorate renal function and attenuate antihypertensive effect. Dual blockade with losartan increases risk of hypotension, hyperkalemia, and renal impairment. Potassium-sparing diuretics increase hyperkalemia risk.",
        },
    },
    {
        "source_id": "demo-losartan",
        "generic_name": "Losartan",
        "brand_names": ["Cozaar", "Losar"],
        "sections": {
            "indications": "Angiotensin II receptor blocker (ARB) indicated for hypertension, diabetic nephropathy, and stroke risk reduction in hypertensive patients with left ventricular hypertrophy.",
            "warnings": "Fetal toxicity: drugs that act directly on the renin-angiotensin system can cause injury and death to the developing fetus.",
            "contraindications": "Do not co-administer with aliskiren in patients with diabetes. Hypersensitivity to losartan.",
            "adverse_reactions": "Dizziness, upper respiratory infection, nasal congestion, back pain, and hyperkalemia.",
            "drug_interactions": "Dual blockade of the renin-angiotensin system with lisinopril increases risks of hypotension, hyperkalemia, and renal dysfunction. NSAIDs such as ibuprofen may reduce antihypertensive efficacy and impair renal function.",
        },
    },
    {
        "source_id": "demo-atorvastatin",
        "generic_name": "Atorvastatin",
        "brand_names": ["Lipitor", "Atorva"],
        "sections": {
            "indications": "HMG-CoA reductase inhibitor (statin) indicated to reduce risk of myocardial infarction, stroke, and lower elevated LDL cholesterol.",
            "warnings": "Myopathy and rhabdomyolysis risk. Persistent elevations in hepatic transaminases can occur.",
            "contraindications": "Active liver disease or unexplained persistent elevations of serum transaminases; hypersensitivity to atorvastatin.",
            "adverse_reactions": "Nasopharyngitis, arthralgia, diarrhea, pain in extremity, and myalgia.",
            "drug_interactions": "Strong CYP3A4 inhibitors (clarithromycin, itraconazole) and cyclosporine increase atorvastatin plasma concentrations and myopathy risk. Large quantities of grapefruit juice may increase exposure.",
        },
    },
    {
        "source_id": "demo-simvastatin",
        "generic_name": "Simvastatin",
        "brand_names": ["Zocor", "Simvotin"],
        "sections": {
            "indications": "HMG-CoA reductase inhibitor indicated to reduce risk of cardiovascular events and treat hyperlipidemia.",
            "warnings": "Risk of myopathy and rhabdomyolysis increases with higher systemic exposure and interacting medications.",
            "contraindications": "Concomitant administration of strong CYP3A4 inhibitors, cyclosporine, danazol, gemfibrozil; active liver disease.",
            "adverse_reactions": "Headache, abdominal pain, constipation, upper respiratory infection, and myalgia.",
            "drug_interactions": "Concomitant use with amlodipine increases simvastatin exposure and myopathy risk. Azithromycin and amiodarone may increase risk of statin-associated muscle symptoms.",
        },
    },
    {
        "source_id": "demo-amlodipine",
        "generic_name": "Amlodipine",
        "brand_names": ["Norvasc", "Amlong"],
        "sections": {
            "indications": "Calcium channel blocker indicated for the treatment of hypertension and coronary artery disease.",
            "warnings": "Symptomatic hypotension is possible, particularly in patients with severe aortic stenosis.",
            "contraindications": "Known sensitivity to amlodipine.",
            "adverse_reactions": "Peripheral edema, fatigue, somnolence, nausea, abdominal pain, and flushing.",
            "drug_interactions": "Co-administration of amlodipine with simvastatin increases systemic exposure of simvastatin. Strong CYP3A4 inhibitors may increase amlodipine levels.",
        },
    },
    {
        "source_id": "demo-omeprazole",
        "generic_name": "Omeprazole",
        "brand_names": ["Prilosec", "Omez", "Losec"],
        "sections": {
            "indications": "Proton pump inhibitor (PPI) indicated for gastroesophageal reflux disease (GERD), duodenal and gastric ulcers, and erosive esophagitis.",
            "warnings": "Long-term use associated with acute interstitial nephritis, Clostridioides difficile-associated diarrhea, bone fracture risk, and hypomagnesemia.",
            "contraindications": "Known hypersensitivity to substituted benzimidazoles; concomitant use with rilpivirine-containing products.",
            "adverse_reactions": "Headache, abdominal pain, nausea, diarrhea, vomiting, and flatulence.",
            "drug_interactions": "Omeprazole inhibits CYP2C19 and reduces activation of clopidogrel, diminishing its antiplatelet activity; avoid concomitant use with clopidogrel. Omeprazole may prolong elimination of warfarin and increase INR.",
        },
    },
    {
        "source_id": "demo-clopidogrel",
        "generic_name": "Clopidogrel",
        "brand_names": ["Plavix", "Clopilet"],
        "sections": {
            "indications": "P2Y12 platelet inhibitor indicated to reduce rate of myocardial infarction and stroke in patients with acute coronary syndrome or recent stroke.",
            "warnings": "Diminished antiplatelet effect in CYP2C19 poor metabolizers. Increases risk of bleeding.",
            "contraindications": "Active pathological bleeding such as peptic ulcer or intracranial hemorrhage.",
            "adverse_reactions": "Bleeding, bruising, gastrointestinal discomfort, and rash.",
            "drug_interactions": "Avoid concomitant use with omeprazole or esomeprazole, which inhibit CYP2C19 and reduce clopidogrel active metabolite levels. Co-administration with warfarin, aspirin, or NSAIDs (ibuprofen) increases bleeding risk. Fluoxetine may also inhibit CYP2C19 activation.",
        },
    },
    {
        "source_id": "demo-amoxicillin",
        "generic_name": "Amoxicillin",
        "brand_names": ["Amoxil", "Mox", "Novamox"],
        "sections": {
            "indications": "Penicillin-class antibacterial indicated for bacterial infections of the ear, nose, throat, genitourinary tract, skin, and lower respiratory tract.",
            "warnings": "Serious and occasionally fatal hypersensitivity (anaphylactic) reactions can occur. Clostridioides difficile-associated diarrhea has been reported.",
            "contraindications": "History of serious hypersensitivity reaction to amoxicillin or other penicillins.",
            "adverse_reactions": "Diarrhea, rash, vomiting, and nausea.",
            "drug_interactions": "Probenecid decreases renal tubular secretion of amoxicillin. Co-administration with allopurinol increases incidence of skin rash. Concomitant use with warfarin may prolong prothrombin time.",
        },
    },
    {
        "source_id": "demo-azithromycin",
        "generic_name": "Azithromycin",
        "brand_names": ["Zithromax", "Z-Pak", "Azithral"],
        "sections": {
            "indications": "Macrolide antibacterial indicated for mild to moderate respiratory, skin, and sexually transmitted bacterial infections.",
            "warnings": "QT prolongation and torsades de pointes risk; hepatotoxicity and anaphylaxis have been reported.",
            "contraindications": "Known hypersensitivity to azithromycin, erythromycin, or any macrolide antibiotic; history of cholestatic jaundice associated with prior azithromycin use.",
            "adverse_reactions": "Diarrhea, nausea, abdominal pain, and loose stools.",
            "drug_interactions": "Concurrent use with warfarin may potentiate anticoagulant effects. Co-administration with simvastatin or other QT-prolonging agents requires caution.",
        },
    },
    {
        "source_id": "demo-ciprofloxacin",
        "generic_name": "Ciprofloxacin",
        "brand_names": ["Cipro", "Ciplox"],
        "sections": {
            "indications": "Fluoroquinolone antibacterial indicated for urinary tract infections, respiratory infections, skin infections, and anthrax exposure.",
            "warnings": "Boxed warning: disabling and potentially irreversible serious adverse reactions including tendinitis, tendon rupture, peripheral neuropathy, and CNS effects.",
            "contraindications": "Known hypersensitivity to fluoroquinolones; concomitant administration with tizanidine.",
            "adverse_reactions": "Nausea, diarrhea, abnormal liver function tests, vomiting, and rash.",
            "drug_interactions": "Ciprofloxacin enhances the anticoagulant effect of warfarin. Concurrent use with ibuprofen or other NSAIDs may increase risk of CNS stimulation and seizures. Multivalent cations (calcium, iron, antacids) reduce absorption.",
        },
    },
    {
        "source_id": "demo-fluoxetine",
        "generic_name": "Fluoxetine",
        "brand_names": ["Prozac", "Sarafem", "Fludac"],
        "sections": {
            "indications": "Selective serotonin reuptake inhibitor (SSRI) indicated for major depressive disorder, obsessive-compulsive disorder, bulimia nervosa, and panic disorder.",
            "warnings": "Suicidal thoughts and behaviors warning in children, adolescents, and young adults. Serotonin syndrome risk.",
            "contraindications": "Concomitant use with MAOIs, pimozide, or thioridazine.",
            "adverse_reactions": "Nausea, insomnia, somnolence, anxiety, tremor, and dry mouth.",
            "drug_interactions": "Concomitant use with sertraline or other serotonergic agents increases serotonin syndrome risk. Co-administration with aspirin, ibuprofen, or warfarin increases bleeding risk. Inhibits CYP2C19, potentially reducing clopidogrel efficacy.",
        },
    },
    {
        "source_id": "demo-sertraline",
        "generic_name": "Sertraline",
        "brand_names": ["Zoloft", "Serta"],
        "sections": {
            "indications": "Selective serotonin reuptake inhibitor (SSRI) indicated for major depressive disorder, OCD, panic disorder, PTSD, and social anxiety disorder.",
            "warnings": "Increased risk of suicidal thinking in young patients; serotonin syndrome and abnormal bleeding risk.",
            "contraindications": "Concomitant use with MAOIs or pimozide; disulfiram with oral concentrate.",
            "adverse_reactions": "Nausea, diarrhea, insomnia, dry mouth, dizziness, and fatigue.",
            "drug_interactions": "Concurrent use with fluoxetine or other SSRIs/SNRIs increases risk of serotonin syndrome. Combining with aspirin, ibuprofen, or warfarin increases risk of gastrointestinal and other bleeding.",
        },
    },
    {
        "source_id": "demo-levothyroxine",
        "generic_name": "Levothyroxine",
        "brand_names": ["Synthroid", "Levoxyl", "Thyronorm", "Eltroxin"],
        "sections": {
            "indications": "Thyroid hormone replacement indicated for hypothyroidism and pituitary TSH suppression.",
            "warnings": "Not for treatment of obesity or weight loss. Over-treatment can cause cardiovascular toxicity.",
            "contraindications": "Uncorrected adrenal insufficiency.",
            "adverse_reactions": "Symptoms of hyperthyroidism when excessive: palpitations, tremor, heat intolerance, weight loss.",
            "drug_interactions": "Omeprazole and other proton pump inhibitors may reduce gastric acid-dependent absorption of levothyroxine. Thyroid hormones increase catabolism of vitamin K-dependent clotting factors, potentiating warfarin effects.",
        },
    },
    {
        "source_id": "demo-furosemide",
        "generic_name": "Furosemide",
        "brand_names": ["Lasix", "Frusenex"],
        "sections": {
            "indications": "Loop diuretic indicated for edema associated with heart failure, cirrhosis, and renal disease, and for hypertension.",
            "warnings": "Excessive diuresis may cause dehydration, blood volume reduction, electrolyte depletion, and ototoxicity.",
            "contraindications": "Anuria and patients with hypersensitivity to furosemide.",
            "adverse_reactions": "Hypokalemia, hyponatremia, dizziness, hypotension, and increased urination.",
            "drug_interactions": "Ibuprofen and other NSAIDs may reduce the natriuretic and antihypertensive effects of furosemide. Co-administration with lisinopril may result in severe hypotension and renal function deterioration.",
        },
    },
    {
        "source_id": "demo-prednisone",
        "generic_name": "Prednisone",
        "brand_names": ["Deltasone", "Rayos", "Wysolone"],
        "sections": {
            "indications": "Corticosteroid indicated for inflammatory, allergic, autoimmune, and neoplastic conditions.",
            "warnings": "Hypothalamic-pituitary-adrenal (HPA) axis suppression, immunosuppression, elevated blood pressure, and hyperglycemia.",
            "contraindications": "Systemic fungal infections and known hypersensitivity to prednisone.",
            "adverse_reactions": "Fluid retention, weight gain, insomnia, mood changes, elevated blood glucose, and gastric irritation.",
            "drug_interactions": "Concurrent use with ibuprofen or aspirin increases risk of gastrointestinal ulceration and bleeding. Corticosteroids may increase blood glucose and antagonize metformin. May alter anticoagulant response to warfarin.",
        },
    },
    {
        "source_id": "demo-cetirizine",
        "generic_name": "Cetirizine",
        "brand_names": ["Zyrtec", "Cetzine", "Okacet"],
        "sections": {
            "indications": "Second-generation antihistamine indicated for relief of allergic rhinitis symptoms and chronic idiopathic urticaria.",
            "warnings": "May cause somnolence; avoid hazardous activities requiring mental alertness if drowsy.",
            "contraindications": "Known hypersensitivity to cetirizine or hydroxyzine.",
            "adverse_reactions": "Somnolence, fatigue, dry mouth, and pharyngitis.",
            "drug_interactions": "Concurrent use with alcohol or other CNS depressants may cause additional reductions in alertness.",
        },
    },
    {
        "source_id": "demo-montelukast",
        "generic_name": "Montelukast",
        "brand_names": ["Singulair", "Montair"],
        "sections": {
            "indications": "Leukotriene receptor antagonist indicated for prophylaxis and chronic treatment of asthma and relief of allergic rhinitis symptoms.",
            "warnings": "Boxed warning for serious neuropsychiatric events including agitation, depression, and sleep disturbances.",
            "contraindications": "Hypersensitivity to any component of this product.",
            "adverse_reactions": "Upper respiratory infection, fever, headache, sore throat, and cough.",
            "drug_interactions": "Phenobarbital and rifampin decrease systemic exposure of montelukast.",
        },
    },
]


def upsert_drug_record(
    db: Session,
    *,
    source: str,
    source_id: str,
    generic_name: str,
    brand_names: list[str],
    sections: dict[str, str],
    source_name: str,
    source_url: str,
    fetched_at: datetime,
) -> Drug:
    """Idempotently insert or update a drug and its label sections."""
    drug = (
        db.query(Drug)
        .filter(Drug.source == source, Drug.source_id == source_id)
        .first()
    )
    if not drug:
        drug = Drug(
            source=source,
            source_id=source_id,
            generic_name=generic_name,
            brand_names=brand_names,
        )
        db.add(drug)
        db.flush()
    else:
        drug.generic_name = generic_name
        drug.brand_names = brand_names
        db.query(LabelSection).filter(LabelSection.drug_id == drug.id).delete()

    for key, text in sections.items():
        if not text:
            continue
        sec_type = SectionType(key) if key in SectionType.__members__ else SectionType.other
        db.add(
            LabelSection(
                drug_id=drug.id,
                section_type=sec_type,
                text=strip_dosing_instructions(text),
                source_name=source_name,
                source_url=source_url,
                fetched_at=fetched_at,
            )
        )
    return drug


def seed_demo_data(db: Session) -> int:
    """Populate the database idempotently with the curated demo label set."""
    now = datetime.now(timezone.utc)
    count = 0
    for item in DEMO_DRUGS:
        upsert_drug_record(
            db,
            source="openFDA-demo",
            source_id=item["source_id"],
            generic_name=item["generic_name"],
            brand_names=item["brand_names"],
            sections=item["sections"],
            source_name="openFDA Drug Label (Curated Demo Snapshot)",
            source_url="https://open.fda.gov/apis/drug/label/",
            fetched_at=now,
        )
        count += 1
    db.commit()
    return count


def ingest_from_openfda(db: Session, limit: int = 100) -> int:
    """Fetch official drug labels from api.fda.gov/drug/label.json idempotently."""
    settings = get_settings()
    fetched_total = 0
    skip = 0
    batch_size = min(100, limit)
    sleep_seconds = 0.3 if settings.openfda_api_key else 1.6

    with httpx.Client(timeout=20.0) as client:
        while fetched_total < limit:
            params: dict[str, str | int] = {
                "limit": min(batch_size, limit - fetched_total),
                "skip": skip,
                "search": "_exists_:openfda.generic_name",
            }
            if settings.openfda_api_key:
                params["api_key"] = settings.openfda_api_key

            resp = client.get(OPENFDA_LABEL_ENDPOINT, params=params)
            resp.raise_for_status()
            payload = resp.json()
            results = payload.get("results", [])
            if not results:
                break

            now = datetime.now(timezone.utc)
            for row in results:
                openfda = row.get("openfda", {})
                generic_list = openfda.get("generic_name", [])
                if not generic_list:
                    continue
                generic_name = generic_list[0].title()
                brand_names = [b.title() for b in openfda.get("brand_name", [])[:10]]
                source_id = row.get("set_id") or row.get("id")
                if not source_id:
                    continue

                sections = {
                    "indications": " ".join(row.get("indications_and_usage", [])),
                    "warnings": " ".join(row.get("warnings", []) or row.get("boxed_warning", [])),
                    "contraindications": " ".join(row.get("contraindications", [])),
                    "adverse_reactions": " ".join(row.get("adverse_reactions", [])),
                    "drug_interactions": " ".join(row.get("drug_interactions", [])),
                }
                upsert_drug_record(
                    db,
                    source="openFDA",
                    source_id=str(source_id),
                    generic_name=generic_name,
                    brand_names=brand_names,
                    sections=sections,
                    source_name="openFDA Drug Label",
                    source_url=f"https://api.fda.gov/drug/label.json?search=set_id:{source_id}",
                    fetched_at=now,
                )
                fetched_total += 1

            db.commit()
            skip += len(results)
            time.sleep(sleep_seconds)

    return fetched_total


def main() -> None:
    parser = argparse.ArgumentParser(description="Ingest openFDA drug labels into MediLens DB.")
    parser.add_argument("--seed-demo", action="store_true", help="Load curated offline demo labels.")
    parser.add_argument("--limit", type=int, default=50, help="Number of openFDA records to fetch.")
    args = parser.parse_args()

    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        if args.seed_demo:
            n = seed_demo_data(db)
            print(f"Seeded {n} curated demo drugs.")
        else:
            n = ingest_from_openfda(db, limit=args.limit)
            print(f"Ingested {n} openFDA drug records.")
    finally:
        db.close()


if __name__ == "__main__":
    main()
