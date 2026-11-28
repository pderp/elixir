#!/usr/bin/env python3
"""
Stage 5: ADME/Toxicity Prediction
- RDKit-based ADMET proxies (LogS, BBB, Caco-2, CYP450 alerts)
- PAINS filter via FilterCatalog
- Structural alerts for hERG, AMES mutagenicity, hepatotoxicity
- Filter compounds failing safety thresholds

Usage:
    python src/stage5_admet.py --input runs/stage4_aging.json
"""

import argparse
import json
import math
import sys
from rdkit import Chem
from rdkit.Chem import (
    Descriptors, Crippen, Lipinski, rdMolDescriptors, QED,
    FilterCatalog
)
from rdkit.Chem.FilterCatalog import FilterCatalogParams

SEED = 42


# --- Structural alert SMARTS ---

# hERG liability alerts (simplified - common hERG-binding motifs)
HERG_ALERTS = [
    ("aryl_piperazine", "c1ccccc1N1CCNCC1"),         # aryl piperazine
    ("arylamide", "c1ccccc1C(=O)N"),                     # aryl amide
    ("tert_amine", "[N+0;D3;H0]([#6])([#6])[#6]"),       # tertiary amine
    ("benzyl_ether", "c1ccccc1CO"),                      # benzyl ether
    ("nitro_aromatic", "c[N+](=O)[O-]"),                # nitro group on aromatic
]

# AMES mutagenicity alerts (simplified)
AMES_ALERTS = [
    ("nitro_aromatic", "c[N+](=O)[O-]"),                # aromatic nitro
    ("azide", "[N-]=[N+]#N1"),                            # azide
    ("hydrazine", "NN"),                                  # hydrazine
    ("alkyl_halide", "[CX2][F,Cl,Br,I]"),                # reactive alkyl halide
    ("epoxide", "C1OC1"),                                 # epoxide
    ("azo", "[N+0]=[N+0]"),                               # azo compound
]

# Hepatotoxicity alerts (simplified)
HEPATOTOX_ALERTS = [
    ("aniline", "c[NH2]"),                                # aniline
    ("thiol", "[SH]"),                                     # thiol
    ("quinone", "C1=CC(=O)C=C[C+]1=O"),                   # quinone (approx)
    ("furan", "c1ccoc1"),                                 # furan ring
    ("hydrazine", "NN"),                                   # hydrazine
]

# PAINS catalog setup
def get_pains_catalog():
    params = FilterCatalogParams()
    params.AddCatalog(FilterCatalogParams.FilterCatalogs.PAINS)
    catalog = FilterCatalog.FilterCatalog(params)
    return catalog

# BRENK alert catalog
def get_brenk_catalog():
    params = FilterCatalogParams()
    params.AddCatalog(FilterCatalogParams.FilterCatalogs.BRENK)
    catalog = FilterCatalog.FilterCatalog(params)
    return catalog

# NIH alert catalog
def get_nih_catalog():
    params = FilterCatalogParams()
    params.AddCatalog(FilterCatalogParams.FilterCatalogs.NIH)
    catalog = FilterCatalog.FilterCatalog(params)
    return catalog


def check_structural_alerts(mol, alerts_list):
    """Check molecule against a list of (name, SMARTS) alert patterns."""
    hits = []
    for name, smarts in alerts_list:
        pattern = Chem.MolFromSmarts(smarts)
        if pattern is not None and mol.HasSubstructMatch(pattern):
            hits.append(name)
    return hits


def compute_admet(smiles):
    """Compute comprehensive ADMET properties using RDKit proxies."""
    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        return None

    props = {}

    # Basic physicochemical properties
    mw = Descriptors.MolWt(mol)
    logp = Crippen.MolLogP(mol)
    tpsa = rdMolDescriptors.CalcTPSA(mol)
    hbd = rdMolDescriptors.CalcNumHBD(mol)
    hba = rdMolDescriptors.CalcNumHBA(mol)
    rot_bonds = rdMolDescriptors.CalcNumRotatableBonds(mol)
    n_rings = rdMolDescriptors.CalcNumRings(mol)
    n_arom_rings = rdMolDescriptors.CalcNumAromaticRings(mol)
    n_stereo = rdMolDescriptors.CalcNumAtomStereoCenters(mol)

    props["molecular_weight"] = round(mw, 2)
    props["logp"] = round(logp, 2)
    props["tpsa"] = round(tpsa, 2)
    props["hbd"] = hbd
    props["hba"] = hba
    props["rotatable_bonds"] = rot_bonds
    props["n_rings"] = n_rings
    props["n_aromatic_rings"] = n_arom_rings
    props["n_stereo_centers"] = n_stereo
    props["qed_score"] = round(QED.qed(mol), 4)

    # --- 1. Solubility (LogS) ---
    # Generalized solubility equation: LogS ~ 0.5 - 0.01(MW - 20) - LogP
    logS = 0.5 - 0.01 * (mw - 20) - logp
    props["predicted_logS"] = round(logS, 2)
    # Solubility classification: good (<-2), moderate (-2 to -4), poor (<-4)
    if logS > -2:
        props["solubility_class"] = "good"
    elif logS > -4:
        props["solubility_class"] = "moderate"
    else:
        props["solubility_class"] = "poor"
    props["solubility_pass"] = logS > -6  # very poorly soluble = fail

    # --- 2. BBB Permeability (BBB proxy) ---
    # Good BBB: LogP 1.5-3.0, TPSA <90, MW <450, HBD <3
    bbb_score = 100.0
    if logp > 5: bbb_score -= 40
    elif logp > 3: bbb_score -= 20
    elif logp < 1: bbb_score -= 15
    if tpsa > 90: bbb_score -= 30
    if mw > 450: bbb_score -= 20
    if hbd > 3: bbb_score -= 15
    props["bbb_permeability_score"] = max(0, round(bbb_score, 1))
    props["bbb_pass"] = bbb_score >= 50

    # --- 3. Caco-2 Permeability proxy ---
    # Good Caco-2: LogP > 1.5, TPSA < 140, MW < 500, HBD < 3
    caco2_score = 100.0
    if logp < 0: caco2_score -= 30
    elif logp < 1.5: caco2_score -= 15
    if tpsa > 140: caco2_score -= 30
    elif tpsa > 100: caco2_score -= 15
    if mw > 500: caco2_score -= 20
    if hbd > 3: caco2_score -= 10
    props["caco2_permeability_score"] = max(0, round(caco2_score, 1))
    props["caco2_pass"] = caco2_score >= 50

    # --- 4. Plasma Protein Binding (PPB) proxy ---
    # High PPB tends to correlate with high LogP
    ppb_estimate = min(logp / 5.0, 1.0) * 100
    props["ppb_binding_proxy"] = round(ppb_estimate, 1)

    # --- 5. hERG Liability ---
    hERG_hits = check_structural_alerts(mol, HERG_ALERTS)
    props["hERG_alerts"] = hERG_hits
    hERG_risk = 0
    if logp > 4 and len(hERG_hits) > 0:
        hERG_risk = 2  # high risk
    elif len(hERG_hits) > 0:
        hERG_risk = 1  # moderate risk
    elif logp > 5:
        hERG_risk = 1  # high LogP alone
    props["hERG_risk_level"] = ["none", "moderate", "high"][hERG_risk]
    props["hERG_pass"] = hERG_risk < 2

    # --- 6. AMES Mutagenicity ---
    ames_hits = check_structural_alerts(mol, AMES_ALERTS)
    props["ames_alerts"] = ames_hits
    props["ames_pass"] = len(ames_hits) == 0

    # --- 7. Hepatotoxicity ---
    hep_hits = check_structural_alerts(mol, HEPATOTOX_ALERTS)
    props["hepatotoxicity_alerts"] = hep_hits
    props["hepatotoxicity_pass"] = len(hep_hits) == 0

    # --- 8. CYP450 Inhibition (proxy) ---
    # High LogP + large MW + aromatic rings -> higher CYP inhibition risk
    cyp_risk = 0
    if logp > 4: cyp_risk += 1
    if mw > 450: cyp_risk += 1
    if n_arom_rings > 2: cyp_risk += 1
    props["cyp_inhibition_risk"] = ["low", "moderate", "high"][min(cyp_risk, 2)]
    props["cyp_pass"] = cyp_risk < 2

    # --- 9. PAINS (Pan Assay Interference Compounds) ---
    pains_catalog = get_pains_catalog()
    pains_entry = pains_catalog.GetFirstMatch(mol)
    props["pains_alert"] = bool(pains_entry)
    if pains_entry:
        props["pains_family"] = pains_entry.GetDescription()
    else:
        props["pains_family"] = None

    # --- 10. BRENK filter ---
    brenk_catalog = get_brenk_catalog()
    brenk_entry = brenk_catalog.GetFirstMatch(mol)
    props["brenk_alert"] = bool(brenk_entry)
    if brenk_entry:
        props["brenk_description"] = brenk_entry.GetDescription()
    else:
        props["brenk_description"] = None

    # --- 11. NIH filter ---
    nih_catalog = get_nih_catalog()
    nih_entry = nih_catalog.GetFirstMatch(mol)
    props["nih_alert"] = bool(nih_entry)
    if nih_entry:
        props["nih_description"] = nih_entry.GetDescription()
    else:
        props["nih_description"] = None

    # --- Safety pass/fail ---
    safety_fail = False
    fail_reasons = []

    if not props["solubility_pass"]:
        safety_fail = True
        fail_reasons.append("low_solubility")
    if not props["hERG_pass"]:
        safety_fail = True
        fail_reasons.append("hERG_high_risk")
    if not props["ames_pass"]:
        safety_fail = True
        fail_reasons.append("ames_alert")
    if not props["hepatotoxicity_pass"]:
        safety_fail = True
        fail_reasons.append("hepatotoxicity_alert")
    if props["pains_alert"]:
        fail_reasons.append("PAINS_alert")
    if not props["cyp_pass"]:
        fail_reasons.append("cyp_inhibition_high")

    props["overall_safety_pass"] = not safety_fail
    props["safety_fail_reasons"] = fail_reasons

    # --- ADMET composite score ---
    admet_score = 100.0
    admet_score -= max(0, -6 - logS) * 5          # solubility penalty
    admet_score -= (100 - props["bbb_permeability_score"]) * 0.15
    admet_score -= (100 - props["caco2_permeability_score"]) * 0.15
    admet_score -= hERG_risk * 10
    admet_score -= len(ames_hits) * 10
    admet_score -= len(hep_hits) * 5
    admet_score -= cyp_risk * 5
    if props["pains_alert"]: admet_score -= 10
    admet_score = max(0, round(admet_score, 1))
    props["admet_composite_score"] = admet_score

    return props


def main():
    parser = argparse.ArgumentParser(description="Stage 5: ADME/Toxicity Prediction")
    parser.add_argument("--input", required=True, help="Input JSON from Stage 4")
    parser.add_argument("--top_n", type=int, default=20, help="Max compounds to process")
    args = parser.parse_args()

    print("Stage 5: ADME/Toxicity Prediction")
    print(f"  Input: {args.input}")
    print(f"  Max compounds: {args.top_n}")
    print()

    with open(args.input) as f:
        data = json.load(f)

    top_compounds = data.get("top_compounds", [])[:args.top_n]
    print(f"Processing {len(top_compounds)} compounds...")

    results = []
    n_pass = 0
    n_fail = 0

    for i, comp in enumerate(top_compounds):
        chembl_id = comp.get("molecule_chembl_id", "")
        smiles = comp.get("smiles")
        target = comp.get("target_symbol", "?")
        composite_score = comp.get("composite_score", 0)

        if not smiles:
            print(f"  [{i+1}] {chembl_id} ({target}): no SMILES - skipping")
            results.append({
                "molecule_chembl_id": chembl_id,
                "target_symbol": target,
                "stage4_composite_score": composite_score,
                "smiles": None,
                "admet": None,
                "admet_pass": False,
                "fail_reasons": ["no_smiles"]
            })
            n_fail += 1
            continue

        admet = compute_admet(smiles)
        if admet is None:
            print(f"  [{i+1}] {chembl_id} ({target}): invalid SMILES")
            results.append({
                "molecule_chembl_id": chembl_id,
                "target_symbol": target,
                "stage4_composite_score": composite_score,
                "smiles": smiles,
                "admet": None,
                "admet_pass": False,
                "fail_reasons": ["invalid_smiles"]
            })
            n_fail += 1
            continue

        admet_pass = admet["overall_safety_pass"]
        if admet_pass:
            n_pass += 1
        else:
            n_fail += 1

        status = "PASS" if admet_pass else "FAIL"
        reasons = admet.get("safety_fail_reasons", [])
        print(f"  [{i+1}] {chembl_id} ({target}): {status} "
              f"ADMET={admet['admet_composite_score']:.1f} "
              f"LogS={admet['predicted_logS']} "
              f"hERG={admet['hERG_risk_level']} "
              f"AMES={'Y' if not admet['ames_pass'] else 'N'} "
              f"PAINS={'Y' if admet['pains_alert'] else 'N'}")
        if not admet_pass:
            print(f"         Fail reasons: {reasons}")

        results.append({
            "molecule_chembl_id": chembl_id,
            "target_symbol": target,
            "stage4_composite_score": composite_score,
            "smiles": smiles,
            "admet": admet,
            "admet_pass": admet_pass,
            "admet_composite_score": admet["admet_composite_score"],
            "fail_reasons": reasons
        })

    # Sort by ADMET composite score
    results.sort(key=lambda x: x.get("admet_composite_score", 0), reverse=True)

    # Top passing compounds
    passing = [r for r in results if r.get("admet_pass")]
    passing.sort(key=lambda x: x.get("admet_composite_score", 0), reverse=True)

    print()
    print("=" * 60)
    print(f"Summary:")
    print(f"  Total compounds processed: {len(results)}")
    print(f"  Safety pass: {n_pass}")
    print(f"  Safety fail: {n_fail}")
    print(f"  Pass rate: {n_pass/len(results)*100:.1f}%" if results else "  N/A")
    print()

    if passing:
        print(f"Top 10 passing compounds:")
        for c in passing[:10]:
            print(f"  {c['molecule_chembl_id']:20s} target={c['target_symbol']:10s} "
                  f"ADMET={c['admet_composite_score']:.1f} "
                  f"LogS={c['admet']['predicted_logS']} "
                  f"BBB={c['admet']['bbb_permeability_score']}")

    output = {
        "stage5": "5_admet",
        "disease": data.get("disease", "aging"),
        "n_compounds_processed": len(results),
        "n_safety_pass": n_pass,
        "n_safety_fail": n_fail,
        "pass_rate": round(n_pass / len(results), 4) if results else 0,
        "admet_results": results,
        "top_passing_compounds": [
            {
                "molecule_chembl_id": r["molecule_chembl_id"],
                "target_symbol": r["target_symbol"],
                "smiles": r["smiles"],
                "admet_composite_score": r["admet_composite_score"],
                "stage4_composite_score": r["stage4_composite_score"],
                "admet_profile": r["admet"],
            }
            for r in passing
        ]
    }

    output_file = args.input.replace("stage4", "stage5")
    with open(output_file, "w") as f:
        json.dump(output, f, indent=2, default=str)

    print(f"\nResults saved to {output_file}")
    print(f"\nFINAL: {len(results)} compounds profiled, {n_pass} pass safety, "
          f"{n_fail} fail safety")


if __name__ == "__main__":
    main()