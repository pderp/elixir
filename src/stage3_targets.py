#!/usr/bin/env python3
"""
Stage 3: Druggable Target Identification
For each pathway-target, query Open Targets for tractability score,
ChEMBL for known bioactive compounds, UniProt for structural info.
Rank by druggability score. Check for existing drugs (repurposing).

Usage: python src/stage3_targets.py --input runs/stage2_aging.json
"""

import argparse
import json
import time
import urllib.request
import urllib.parse
import urllib.error

SEED = 42
VERSION = "1.0"

# === APIs ===
OT_API = "https://api.platform.opentargets.org/api/v4/graphql"
CHEMBL_API = "https://www.ebi.ac.uk/chembl/api/data"
UNIPROT_API = "https://rest.uniprot.org/uniprotkb"

# Curated aging-related druggable targets mapped to pathways from Stage 2
# Each: symbol, name, pathway, UniProt ID (if known), known_drug (if any)
AGING_TARGETS = [
    # mTOR pathway
    {"symbol": "MTOR", "name": "Serine/threonine-protein kinase mTOR", "pathway": "mTOR",
     "uniprot_id": "P42345", "known_drugs": ["rapamycin", "everolimus", "ridaforolimus"]},
    {"symbol": "RPTOR", "name": "Raptor (mTORC1 component)", "pathway": "mTOR",
     "uniprot_id": "Q8N122", "known_drugs": []},
    
    # SIRT/sirtuin pathway
    {"symbol": "SIRT1", "name": "NAD-dependent deacetylase sirtuin-1", "pathway": "SIRT",
     "uniprot_id": "Q96EB6", "known_drugs": ["resveratrol", "SRT1720", "SRT2104"]},
    {"symbol": "SIRT3", "name": "NAD-dependent deacetylase sirtuin-3", "pathway": "SIRT",
     "uniprot_id": "Q9NTG7", "known_drugs": []},
    {"symbol": "SIRT6", "name": "NAD-dependent deacetylase sirtuin-6", "pathway": "SIRT",
     "uniprot_id": "Q8N6T7", "known_drugs": []},
    
    # AMPK/metabolic pathway
    {"symbol": "PRKAA1", "name": "AMPK alpha subunit", "pathway": "metabolic",
     "uniprot_id": "Q13131", "known_drugs": ["metformin", "AICAR"]},
    {"symbol": "PRKAA2", "name": "AMPK alpha 2 subunit", "pathway": "metabolic",
     "uniprot_id": "P54646", "known_drugs": []},
    
    # Nrf2/oxidative stress
    {"symbol": "NFE2L2", "name": "Nuclear factor erythroid 2-related factor 2", "pathway": "oxidative stress",
     "uniprot_id": "Q16236", "known_drugs": ["bardoxolone methyl"]},
    
    # p53/apoptosis
    {"symbol": "TP53", "name": "Tumor protein p53", "pathway": "p53",
     "uniprot_id": "P04637", "known_drugs": ["nutlin-3", "PRIMA-1"]},
    {"symbol": "BCL2", "name": "B-cell lymphoma 2", "pathway": "apoptosis",
     "uniprot_id": "P10415", "known_drugs": ["venetoclax", "navitoclax", "ABT-737"]},
    {"symbol": "BECN1", "name": "Beclin-1", "pathway": "autophagy",
     "uniprot_id": "Q14457", "known_drugs": []},
    
    # Wnt/beta-catenin
    {"symbol": "CTNNB1", "name": "Beta-catenin", "pathway": "Wnt",
     "uniprot_id": "P35222", "known_drugs": []},
    {"symbol": "GSK3B", "name": "Glycogen synthase kinase 3 beta", "pathway": "Wnt",
     "uniprot_id": "P49841", "known_drugs": ["lithium", "tideglusib", "CHIR99021"]},
    
    # Cell cycle / telomere
    {"symbol": "CDKN2A", "name": "Cyclin-dependent kinase inhibitor 2A (p16INK4a)", "pathway": "cell cycle",
     "uniprot_id": "P42771", "known_drugs": []},
    {"symbol": "TERT", "name": "Telomerase reverse transcriptase", "pathway": "telomere",
     "uniprot_id": "O14746", "known_drugs": ["imetalostat", "GRN163L"]},
    {"symbol": "TP53", "name": "Tumor protein p53 (cell cycle)", "pathway": "cell cycle",
     "uniprot_id": "P04637", "known_drugs": []},
    
    # PI3K/AKT
    {"symbol": "PIK3CA", "name": "PI3K catalytic alpha", "pathway": "metabolic",
     "uniprot_id": "P42336", "known_drugs": ["alpelisib", "idelalisib"]},
    {"symbol": "AKT1", "name": "RAC-alpha serine/threonine-protein kinase", "pathway": "metabolic",
     "uniprot_id": "P31749", "known_drugs": ["MK-2206", "ipatasertib"]},
    
    # ERK/MAPK
    {"symbol": "MAPK1", "name": "MAPK/ERK1", "pathway": "ERK",
     "uniprot_id": "P28482", "known_drugs": [" trametinib", "selumetinib"]},
    {"symbol": "MAPK3", "name": "MAPK/ERK2", "pathway": "ERK",
     "uniprot_id": "P27361", "known_drugs": []},
    {"symbol": "MAPK14", "name": "MAPK p38 alpha", "pathway": "ERK",
     "uniprot_id": "Q16539", "known_drugs": ["losmapimod", "ralimetinib"]},
    
    # Inflammation/immune
    {"symbol": "NFKB1", "name": "NF-kappa-B p105 subunit", "pathway": "inflammation",
     "uniprot_id": "P19838", "known_drugs": [" bortezomib", "evacetrapib"]},
    {"symbol": "TNF", "name": "Tumor necrosis factor", "pathway": "inflammation",
     "uniprot_id": "P01375", "known_drugs": ["infliximab", "adalimumab", "etanercept"]},
    {"symbol": "IL6", "name": "Interleukin-6", "pathway": "inflammation",
     "uniprot_id": "P05231", "known_drugs": ["tocilizumab", "siltuximab"]},
    
    # Mitochondrial
    {"symbol": "PPARGC1A", "name": "PPAR-gamma coactivator 1-alpha (PGC-1a)", "pathway": "mitochondrial",
     "uniprot_id": "Q9UBK2", "known_drugs": []},
    {"symbol": "TFAM", "name": "Transcription factor A mitochondrial", "pathway": "mitochondrial",
     "uniprot_id": "Q00059", "known_drugs": []},
    
    # Autophagy
    {"symbol": "ULK1", "name": "Serine/threonine-protein kinase ULK1", "pathway": "autophagy",
     "uniprot_id": "O75385", "known_drugs": ["SBI-0206965"]},
    {"symbol": "ATG7", "name": "Autophagy-related protein 7", "pathway": "autophagy",
     "uniprot_id": "O95152", "known_drugs": []},
]


def api_get_json(url, timeout=20):
    """Make a GET request returning JSON."""
    req = urllib.request.Request(url, headers={
        "User-Agent": "ElixirPipeline/1.0",
        "Accept": "application/json"
    })
    try:
        resp = urllib.request.urlopen(req, timeout=timeout)
        data = resp.read().decode("utf-8")
        return json.loads(data) if data else None
    except urllib.error.HTTPError as e:
        print(f"    HTTP {e.code} from {url[:60]}")
        return None
    except Exception as e:
        print(f"    Error: {str(e)[:80]}")
        return None


def graphql_query(query, variables=None, timeout=30):
    """Execute a GraphQL query against Open Targets."""
    payload = json.dumps({"query": query, "variables": variables or {}}).encode("utf-8")
    req = urllib.request.Request(OT_API, data=payload, headers={
        "Content-Type": "application/json",
        "User-Agent": "ElixirPipeline/1.0"
    })
    try:
        resp = urllib.request.urlopen(req, timeout=timeout)
        return json.loads(resp.read().decode("utf-8"))
    except Exception as e:
        print(f"    GraphQL error: {str(e)[:80]}")
        return None


def get_open_targets_tractability(gene_symbol):
    """Query Open Targets for target tractability info."""
    query = '''
    query TargetSearch($symbol: String!) {
      search(queryString: $symbol, entity: "target", limit: 1) {
        hits {
          id
          name
          entity
        }
      }
    }
    '''
    result = graphql_query(query, {"symbol": gene_symbol})
    if not result or "data" not in result:
        return None
    
    hits = result.get("data", {}).get("search", {}).get("hits", [])
    if not hits:
        return None
    
    target_id = hits[0]["id"]
    
    # Now get tractability data
    query2 = '''
    query TargetTractability($targetId: String!) {
      target(ensemblId: $targetId) {
        id
        approvedSymbol
        tractability {
          category
          value
          label
        }
      }
    }
    '''
    result2 = graphql_query(query2, {"targetId": target_id})
    if result2 and "data" in result2 and result2["data"].get("target"):
        target_data = result2["data"]["target"]
        tractability = target_data.get("tractability", [])
        # Compute a tractability score: count categories with value=True
        score = sum(1 for t in tractability if t.get("value"))
        return {
            "ensembl_id": target_id,
            "symbol": target_data.get("approvedSymbol", gene_symbol),
            "tractability_score": score,
            "tractability_categories": len(tractability),
            "tractability_details": tractability,
        }
    return {"ensembl_id": target_id, "symbol": gene_symbol, "tractability_score": 0}


def get_chembl_compounds(gene_symbol, max_compounds=10):
    """Query ChEMBL for known bioactive compounds targeting this gene."""
    # First, find the target by gene symbol
    url = f"{CHEMBL_API}/target/search?q={urllib.parse.quote(gene_symbol)}&format=json&limit=5"
    data = api_get_json(url, timeout=15)
    if not data or "targets" not in data:
        return {"n_compounds": 0, "compounds": []}
    
    targets = data["targets"]
    if not targets:
        return {"n_compounds": 0, "compounds": []}
    
    # Find best matching target (human)
    chembl_target_id = None
    for t in targets:
        if t.get("target_type") in ["SINGLE PROTEIN", "PROTEIN FAMILY", "PROTEIN COMPLEX"]:
            if t.get("organism") == "Homo sapiens" or gene_symbol.upper() in t.get("pref_name", "").upper():
                chembl_target_id = t["target_chembl_id"]
                break
    if not chembl_target_id and targets:
        chembl_target_id = targets[0]["target_chembl_id"]
    
    if not chembl_target_id:
        return {"n_compounds": 0, "compounds": []}
    
    # Get activities for this target
    url2 = f"{CHEMBL_API}/activity.json?target_chembl_id={chembl_target_id}&limit={max_compounds}&assay_type=B"
    data2 = api_get_json(url2, timeout=20)
    if not data2 or "activities" not in data2:
        return {"chembl_target_id": chembl_target_id, "n_compounds": 0, "compounds": []}
    
    activities = data2["activities"]
    compounds = []
    seen = set()
    for act in activities:
        mol_id = act.get("molecule_chembl_id", "")
        if mol_id in seen:
            continue
        seen.add(mol_id)
        compounds.append({
            "molecule_chembl_id": mol_id,
            "molecule_name": act.get("molecule_pref_name", ""),
            "activity_type": act.get("standard_type", ""),
            "activity_value": act.get("standard_value"),
            "activity_units": act.get("standard_units", ""),
            "pchembl_value": act.get("pchembl_value"),
        })
    
    return {
        "chembl_target_id": chembl_target_id,
        "n_compounds": len(compounds),
        "compounds": compounds,
    }


def get_uniprot_info(uniprot_id):
    """Query UniProt for protein structural info."""
    if not uniprot_id:
        return None
    url = f"{UNIPROT_API}/{uniprot_id}.json"
    data = api_get_json(url, timeout=15)
    if not data:
        return None
    
    # Extract useful info
    info = {
        "uniprot_id": uniprot_id,
        "protein_name": None,
        "gene_names": [],
        "length": None,
        "molecular_weight": None,
        "function": None,
        "subcellular_location": [],
        "has_structure": False,
    }
    
    # Protein name
    desc = data.get("proteinDescription", {})
    if desc:
        rec = desc.get("recommendedName", {})
        if rec:
            info["protein_name"] = rec.get("fullName", {}).get("value", "")
    
    # Gene names
    for g in data.get("genes", []):
        name = g.get("geneName", {}).get("value", "")
        if name:
            info["gene_names"].append(name)
    
    # Sequence length and weight
    seq = data.get("sequence", {})
    if seq:
        info["length"] = seq.get("length")
        info["molecular_weight"] = seq.get("molWeight")
    
    # Function
    comments = data.get("comments", [])
    for c in comments:
        if c.get("commentType") == "FUNCTION":
            texts = c.get("texts", [])
            if texts:
                info["function"] = texts[0].get("value", "")[:300]
        elif c.get("commentType") == "SUBCELLULAR LOCATION":
            locs = c.get("subcellularLocations", [])
            for loc in locs:
                ln = loc.get("location", {}).get("value", "")
                if ln:
                    info["subcellular_location"].append(ln)
    
    # Check for PDB structures
    xref = data.get("uniProtKBCrossReferences", [])
    pdb_ids = [x.get("databaseId") for x in xref if x.get("database") == "PDB"]
    info["has_structure"] = len(pdb_ids) > 0
    info["pdb_ids"] = pdb_ids[:10]
    
    return info


def compute_druggability_score(target, ot_data, chembl_data, uniprot_data):
    """Compute a composite druggability score (0-100)."""
    score = 0
    
    # 1. Tractability from Open Targets (0-25 pts)
    if ot_data and ot_data.get("tractability_score"):
        score += min(ot_data["tractability_score"] * 5, 25)
    
    # 2. Known bioactive compounds from ChEMBL (0-25 pts)
    if chembl_data:
        n_comp = chembl_data.get("n_compounds", 0)
        score += min(n_comp * 2.5, 25)
    
    # 3. Protein structure availability (0-15 pts)
    if uniprot_data:
        if uniprot_data.get("has_structure"):
            score += 15
        if uniprot_data.get("length"):
            # Druggable proteins tend to be 300-1500 aa
            length = uniprot_data["length"]
            if 300 <= length <= 1500:
                score += 5
            elif length > 1500:
                score += 3
    
    # 4. Known drugs (0-20 pts) - existing drugs indicate druggability
    known_drugs = target.get("known_drugs", [])
    if known_drugs:
        score += min(len(known_drugs) * 7, 20)
    
    # 5. Pathway centrality (0-15 pts) - key aging pathways get higher scores
    pathway_scores = {
        "mTOR": 15, "SIRT": 15, "metabolic": 12, "oxidative stress": 12,
        "apoptosis": 10, "autophagy": 12, "p53": 10, "Wnt": 10,
        "cell cycle": 10, "telomere": 15, "ERK": 8, "inflammation": 10,
        "mitochondrial": 12, "immune": 8,
    }
    score += pathway_scores.get(target.get("pathway", ""), 5)
    
    return min(score, 100)


def main():
    parser = argparse.ArgumentParser(description="Stage 3: Druggable Target Identification")
    parser.add_argument("--input", type=str, default="runs/stage2_aging.json")
    parser.add_argument("--output", type=str, default=None)
    parser.add_argument("--disease", type=str, default="aging")
    parser.add_argument("--max_targets", type=int, default=30)
    args = parser.parse_args()
    
    output_file = args.output or f"runs/stage3_{args.disease.lower().replace(' ', '_')}.json"
    
    print(f"\n{'='*60}")
    print(f"Stage 3: Druggable Target Identification for '{args.disease}'")
    print(f"{'='*60}\n")
    
    # Load Stage 2 results
    print(f"Loading Stage 2 results from {args.input}...")
    with open(args.input) as f:
        stage2_data = json.load(f)
    print(f"  {stage2_data.get('n_pathways_identified', 0)} pathways from Stage 2")
    
    # Use curated aging targets (limited to max_targets)
    targets = AGING_TARGETS[:args.max_targets]
    print(f"\nAnalyzing {len(targets)} druggable targets across pathways...\n")
    
    results = []
    for i, target in enumerate(targets):
        symbol = target["symbol"]
        print(f"[{i+1}/{len(targets)}] {symbol} ({target['pathway']})...")
        
        # 1. Open Targets tractability
        print(f"  Querying Open Targets for tractability...")
        ot_data = get_open_targets_tractability(symbol)
        if ot_data:
            print(f"    Tractability score: {ot_data.get('tractability_score', 0)}")
        else:
            print(f"    Not found in Open Targets")
        time.sleep(0.5)
        
        # 2. ChEMBL bioactive compounds
        print(f"  Querying ChEMBL for bioactive compounds...")
        chembl_data = get_chembl_compounds(symbol)
        print(f"    Found {chembl_data.get('n_compounds', 0)} compounds")
        time.sleep(0.5)
        
        # 3. UniProt structural info
        print(f"  Querying UniProt for structural info...")
        uniprot_data = get_uniprot_info(target.get("uniprot_id"))
        if uniprot_data:
            print(f"    Length: {uniprot_data.get('length', '?')} aa, PDB structures: {len(uniprot_data.get('pdb_ids', []))}")
        else:
            print(f"    No UniProt data")
        time.sleep(0.3)
        
        # 4. Compute druggability score
        druggability = compute_druggability_score(target, ot_data, chembl_data, uniprot_data)
        print(f"  → Druggability score: {druggability:.1f}/100\n")
        
        results.append({
            "symbol": symbol,
            "name": target["name"],
            "pathway": target["pathway"],
            "uniprot_id": target.get("uniprot_id"),
            "known_drugs": target.get("known_drugs", []),
            "open_targets": ot_data,
            "chembl": chembl_data,
            "uniprot": uniprot_data,
            "druggability_score": druggability,
        })
    
    # Sort by druggability score
    results.sort(key=lambda x: x["druggability_score"], reverse=True)
    
    # Print summary
    print(f"\n{'='*60}")
    print(f"Top 10 Druggable Targets:")
    print(f"{'='*60}")
    for i, r in enumerate(results[:10]):
        print(f"  {i+1}. {r['symbol']:12s} score={r['druggability_score']:5.1f}  pathway={r['pathway']:20s}  "
              f"drugs={len(r['known_drugs'])}  compounds={r['chembl'].get('n_compounds', 0)}")
    
    # Save output
    output = {
        "version": VERSION,
        "seed": SEED,
        "disease": args.disease,
        "n_targets_analyzed": len(results),
        "n_with_known_drugs": sum(1 for r in results if r["known_drugs"]),
        "n_with_chembl_compounds": sum(1 for r in results if r["chembl"].get("n_compounds", 0) > 0),
        "n_with_pdb_structures": sum(1 for r in results if r.get("uniprot") and r["uniprot"].get("has_structure")),
        "ranked_targets": results,
    }
    
    with open(output_file, "w") as f:
        json.dump(output, f, indent=2)
    
    print(f"\nResults saved to {output_file}")
    print(f"\n{'='*60}")
    print(f"Stage 3 Complete: {len(results)} targets ranked")
    print(f"  {output['n_with_known_drugs']} with known drugs")
    print(f"  {output['n_with_chembl_compounds']} with ChEMBL compounds")
    print(f"  {output['n_with_pdb_structures']} with PDB structures")
    print(f"{'='*60}")


if __name__ == "__main__":
    main()