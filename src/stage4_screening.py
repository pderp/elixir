#!/usr/bin/env python3
"""
Stage 4: Molecular Design & Virtual Screening
- Fetch SMILES via ChEMBL batch API (fast - all at once)
- Fetch PDB structures from RCSB by UniProt accession
- Generate RDKit molecular descriptors and drug-likeness scores
- Rank compounds by composite score (activity + drug-likeness + synthetic accessibility proxy)

Usage:
    python src/stage4_screening.py --input runs/stage3_aging.json --top_targets 5 --top_compounds 10
"""

import argparse
import json
import os
import sys
import time
import requests
from rdkit import Chem
from rdkit.Chem import AllChem, Descriptors, Crippen, Lipinski, QED, rdMolDescriptors

SEED = 42


def fetch_smiles_batch_chembl(chembl_ids, timeout=30):
    """Fetch canonical SMILES for multiple ChEMBL IDs in one batch request.
    Returns dict: {chembl_id: (smiles, mw)}"""
    results = {}
    if not chembl_ids:
        return results

    # Process in chunks of 50 to avoid URL length limits
    for chunk_start in range(0, len(chembl_ids), 50):
        chunk = chembl_ids[chunk_start:chunk_start+50]
        ids_str = ",".join(chunk)
        url = f"https://www.ebi.ac.uk/chembl/api/data/molecule.json?molecule_chembl_id__in={ids_str}&limit=50"
        headers = {"Accept": "application/json"}
        try:
            r = requests.get(url, headers=headers, timeout=timeout)
            if r.status_code == 200:
                data = r.json()
                for mol in data.get("molecules", []):
                    mid = mol.get("molecule_chembl_id", "")
                    structures = mol.get("molecule_structures", {})
                    smiles = structures.get("canonical_smiles")
                    if not smiles:
                        smiles = structures.get("standard_smiles") or structures.get("isomeric_smiles")
                    if not smiles:
                        props = mol.get("molecule_properties", {})
                        smiles = props.get("canonical_smiles")
                    results[mid] = (smiles, None)
        except Exception as e:
            print(f"    Batch fetch error: {e}")
    return results


def fetch_pdb_structures(uniprot_id, timeout=15):
    """Search RCSB PDB for structures by UniProt accession."""
    url = "https://search.rcsb.org/rcsbsearch/v2/query"
    query = {
        "query": {
            "type": "terminal",
            "service": "text",
            "parameters": {
                "attribute": "rcsb_polymer_entity_container_identifiers.reference_sequence_identifiers.database_accession",
                "operator": "in",
                "value": [uniprot_id]
            }
        },
        "return_type": "entry",
        "request_options": {"return_all_hits": True}
    }
    try:
        r = requests.post(url, json=query, timeout=timeout)
        if r.status_code == 200:
            data = r.json()
            results = data.get("result_set", [])
            pdb_ids = [item.get("identifier") for item in results if item.get("identifier")]
            return pdb_ids[:10]
    except:
        pass
    return []


def compute_molecular_properties(smiles):
    """Compute RDKit molecular properties and drug-likeness scores."""
    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        return None

    props = {
        "smiles": smiles,
        "molecular_weight": round(Descriptors.MolWt(mol), 2),
        "logp": round(Crippen.MolLogP(mol), 2),
        "tpsa": round(rdMolDescriptors.CalcTPSA(mol), 2),
        "hbd": Lipinski.NumHDonors(mol),
        "hba": Lipinski.NumHAcceptors(mol),
        "rotatable_bonds": Lipinski.NumRotatableBonds(mol),
        "n_rings": rdMolDescriptors.CalcNumRings(mol),
        "n_aromatic_rings": rdMolDescriptors.CalcNumAromaticRings(mol),
        "n_heavy_atoms": mol.GetNumHeavyAtoms(),
        "qed_score": round(QED.qed(mol), 4),
    }

    # Lipinski Rule of Five
    lipinski_pass = (
        props["molecular_weight"] <= 500 and
        props["logp"] <= 5 and
        props["hbd"] <= 5 and
        props["hba"] <= 10
    )
    props["lipinski_pass"] = lipinski_pass

    # Lipinski violations count
    lipinski_violations = 0
    if props["molecular_weight"] > 500: lipinski_violations += 1
    if props["logp"] > 5: lipinski_violations += 1
    if props["hbd"] > 5: lipinski_violations += 1
    if props["hba"] > 10: lipinski_violations += 1
    props["lipinski_violations"] = lipinski_violations

    # Veber rules
    props["veber_pass"] = props["tpsa"] <= 140 and props["rotatable_bonds"] <= 10

    # Synthetic accessibility heuristic (lower = easier)
    n_stereo = rdMolDescriptors.CalcNumAtomStereoCenters(mol)
    sa_score = (
        0.5 * min(props["n_rings"] / 6, 1.0) +
        0.3 * min(props["molecular_weight"] / 600, 1.0) +
        0.2 * min(n_stereo / 8, 1.0)
    )
    props["n_stereo_centers"] = n_stereo
    props["sa_heuristic"] = round(sa_score, 3)

    # Composite drug-likeness score (0-100)
    drug_score = 100.0
    if not lipinski_pass:
        drug_score -= 15 * lipinski_violations
    if not props["veber_pass"]:
        drug_score -= 10
    if props["tpsa"] > 150:
        drug_score -= 10
    if props["molecular_weight"] > 600:
        drug_score -= 10
    if props["n_rings"] > 8:
        drug_score -= 5
    if props["n_stereo_centers"] > 5:
        drug_score -= 5
    drug_score = max(0, drug_score)
    props["druglikeness_score"] = round(drug_score, 1)

    return props


def process_target(target, smiles_cache, top_n_compounds=10):
    """Process a single target: PDB fetch + compute properties for compounds."""
    symbol = target.get("symbol", "?")
    uniprot_id = target.get("uniprot_id", "")
    chembl_data = target.get("chembl", {})
    compounds = chembl_data.get("compounds", [])[:top_n_compounds]

    print(f"  Processing {symbol} (UniProt: {uniprot_id}) - {len(compounds)} compounds")

    # Fetch PDB structures
    pdb_ids = []
    if uniprot_id and uniprot_id != "?":
        pdb_ids = fetch_pdb_structures(uniprot_id)
        print(f"    PDB structures: {len(pdb_ids)} found")

    # Fetch SMILES and compute properties for each compound
    scored_compounds = []
    for i, comp in enumerate(compounds):
        chembl_id = comp.get("molecule_chembl_id", "")
        pchembl = float(comp.get("pchembl_value", 0) or 0)
        activity_value = float(comp.get("activity_value", 0) or 0)
        activity_type = comp.get("activity_type", "")

        if not chembl_id:
            continue

        smiles, _ = smiles_cache.get(chembl_id, (None, None))

        if not smiles:
            print(f"    [{i+1}] {chembl_id}: no SMILES found (skipping)")
            scored_compounds.append({
                "molecule_chembl_id": chembl_id,
                "activity_type": activity_type,
                "activity_value": activity_value,
                "pchembl_value": pchembl,
                "smiles": None,
                "molecular_properties": None,
                "composite_score": pchembl,
                "note": "No SMILES available"
            })
            continue

        # Compute molecular properties
        props = compute_molecular_properties(smiles)
        if props is None:
            print(f"    [{i+1}] {chembl_id}: invalid SMILES")
            continue

        # Composite score: 60% activity (pchembl scaled) + 40% drug-likeness
        activity_score = min(pchembl * 10, 100)
        composite = 0.6 * activity_score + 0.4 * props["druglikeness_score"]

        print(f"    [{i+1}] {chembl_id}: MW={props['molecular_weight']}, "
              f"LogP={props['logp']}, QED={props['qed_score']}, score={composite:.1f}")

        scored_compounds.append({
            "molecule_chembl_id": chembl_id,
            "activity_type": activity_type,
            "activity_value": activity_value,
            "pchembl_value": pchembl,
            "smiles": smiles,
            "smiles_source": "chembl_batch",
            "molecular_properties": props,
            "composite_score": round(composite, 2)
        })

    scored_compounds.sort(key=lambda x: x.get("composite_score", 0), reverse=True)

    return {
        "symbol": symbol,
        "uniprot_id": uniprot_id,
        "pathway": target.get("pathway", ""),
        "druggability_score": target.get("druggability_score", 0),
        "pdb_structures": pdb_ids,
        "n_compounds_scored": len(scored_compounds),
        "n_with_smiles": sum(1 for c in scored_compounds if c.get("smiles")),
        "scored_compounds": scored_compounds
    }


def main():
    parser = argparse.ArgumentParser(description="Stage 4: Molecular Design & Virtual Screening")
    parser.add_argument("--input", required=True, help="Input JSON from Stage 3")
    parser.add_argument("--top_targets", type=int, default=5, help="Number of top targets to process")
    parser.add_argument("--top_compounds", type=int, default=10, help="Max compounds per target")
    args = parser.parse_args()

    print(f"Stage 4: Molecular Design & Virtual Screening")
    print(f"  Input: {args.input}")
    print(f"  Top targets: {args.top_targets}")
    print(f"  Max compounds per target: {args.top_compounds}")
    print()

    with open(args.input) as f:
        data = json.load(f)

    ranked_targets = data.get("ranked_targets", [])
    top_targets = ranked_targets[:args.top_targets]

    print(f"Processing {len(top_targets)} targets...")

    # Collect all ChEMBL IDs for batch fetch
    all_chembl_ids = set()
    for target in top_targets:
        comps = target.get("chembl", {}).get("compounds", [])[:args.top_compounds]
        for c in comps:
            cid = c.get("molecule_chembl_id", "")
            if cid:
                all_chembl_ids.add(cid)

    all_chembl_ids = list(all_chembl_ids)
    print(f"  Total unique ChEMBL IDs: {len(all_chembl_ids)}")

    # Batch fetch SMILES from ChEMBL
    print(f"  Batch fetching SMILES from ChEMBL API...")
    t0 = time.time()
    smiles_cache = fetch_smiles_batch_chembl(all_chembl_ids)
    fetch_time = time.time() - t0
    n_smiles = sum(1 for v in smiles_cache.values() if v[0])
    print(f"  Fetched {n_smiles}/{len(all_chembl_ids)} SMILES in {fetch_time:.1f}s")
    print()

    # Process each target
    results = []
    for target in top_targets:
        result = process_target(target, smiles_cache, top_n_compounds=args.top_compounds)
        results.append(result)
        print()

    total_compounds = sum(r["n_compounds_scored"] for r in results)
    total_with_smiles = sum(r["n_with_smiles"] for r in results)
    total_pdb = sum(len(r["pdb_structures"]) for r in results)

    print("=" * 60)
    print(f"Summary:")
    print(f"  Targets processed: {len(results)}")
    print(f"  Total compounds: {total_compounds}")
    print(f"  Compounds with SMILES: {total_with_smiles}")
    print(f"  PDB structures found: {total_pdb}")

    all_compounds = []
    for r in results:
        for c in r["scored_compounds"]:
            c["target_symbol"] = r["symbol"]
            c["target_uniprot"] = r["uniprot_id"]
            all_compounds.append(c)
    all_compounds.sort(key=lambda x: x.get("composite_score", 0), reverse=True)

    print(f"\nTop 10 compounds by composite score:")
    for c in all_compounds[:10]:
        print(f"  {c['molecule_chembl_id']:20s} target={c['target_symbol']:10s} "
              f"score={c['composite_score']:.1f} pchembl={c.get('pchembl_value',0)}")

    output = {
        "stage": "stage4_screening",
        "disease": data.get("disease", "aging"),
        "n_targets_processed": len(results),
        "n_compounds_total": total_compounds,
        "n_compounds_with_smiles": total_with_smiles,
        "n_pdb_structures": total_pdb,
        "smiles_fetch_time_s": round(fetch_time, 1),
        "targets": results,
        "top_compounds": all_compounds[:20]
    }

    output_file = args.input.replace("stage3", "stage4")
    with open(output_file, "w") as f:
        json.dump(output, f, indent=2, default=str)

    print(f"\nResults saved to {output_file}")

    hits = sum(1 for c in all_compounds if c.get("molecular_properties") and
               c["molecular_properties"].get("lipinski_pass"))
    print(f"\nFINAL: {total_compounds} compounds scored, {total_with_smiles} with SMILES, "
          f"{hits} Lipinski-passing, {total_pdb} PDB structures found")


if __name__ == "__main__":
    main()