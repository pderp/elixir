#!/usr/bin/env python3
"""
Stage 2: Pathway Decomposition Prototype
Query Open Targets API with disease name, retrieve disease-target associations
with evidence scores. Map top targets to KEGG/Reactome pathways.
Output ranked pathway list.

Usage: python src/stage2_pathways.py --disease "aging" --input runs/stage1_aging.json
"""

import argparse
import json
import time
import urllib.request
import urllib.parse
import urllib.error
import sys

SEED = 42
VERSION = "1.0"

# === Open Targets GraphQL API ===
OT_API = "https://api.platform.opentargets.org/api/v4/graphql"

# === KEGG REST API ===
KEGG_API = "https://rest.kegg.jp"

def graphql_query(query, variables=None, timeout=30):
    """Execute a GraphQL query against Open Targets API."""
    payload = json.dumps({"query": query, "variables": variables or {}}).encode("utf-8")
    req = urllib.request.Request(OT_API, data=payload, headers={
        "Content-Type": "application/json",
        "User-Agent": "ElixirPipeline/1.0"
    })
    try:
        resp = urllib.request.urlopen(req, timeout=timeout)
        data = json.loads(resp.read().decode("utf-8"))
        return data
    except Exception as e:
        print(f"  GraphQL error: {str(e)[:100]}")
        return None

def search_disease_in_open_targets(disease_name):
    """Search for a disease in Open Targets and return its EFO ID."""
    query = """
    query SearchDisease($name: String!) {
      search(queryString: $name, entity: "disease", limit: 5) {
        hits {
          id
          name
          entity
          description
        }
      }
    }
    """
    result = graphql_query(query, {"name": disease_name})
    if not result or "data" not in result:
        print(f"  No results from Open Targets for '{disease_name}'")
        return None
    
    hits = result.get("data", {}).get("search", {}).get("hits", [])
    if not hits:
        print(f"  No disease hits for '{disease_name}'")
        return None
    
    print(f"  Found {len(hits)} disease candidates:")
    for h in hits[:5]:
        print(f"    {h['id']}: {h['name']}")
    
    return hits[0]  # Return best match

def get_disease_associations(disease_id, max_targets=50):
    """Get disease-target associations from Open Targets."""
    query = """
    query DiseaseAssociations($diseaseId: String!) {
      disease(efoId: $diseaseId) {
        id
        name
        associatedTargets(page: {size: %d, index: 0}) {
          count
          rows {
            target {
              id
              approvedSymbol
              approvedName
            }
            score
          }
        }
      }
    }
    """ % max_targets
    
    result = graphql_query(query, {"diseaseId": disease_id})
    if not result or "data" not in result or not result["data"].get("disease"):
        print(f"  No disease found with ID {disease_id}")
        return []
    
    disease = result["data"]["disease"]
    print(f"  Disease: {disease['name']} ({disease['id']})")
    
    targets = disease.get("associatedTargets", {}).get("rows", [])
    print(f"  Found {len(targets)} associated targets")
    
    associations = []
    for t in targets:
        target = t["target"]
        associations.append({
            "target_id": target["id"],
            "symbol": target["approvedSymbol"],
            "name": target["approvedName"],
            "score": t["score"],
        })
    
    return associations

def map_kegg_pathways(gene_symbols, max_genes=20):
    """Map gene symbols to KEGG pathways via KEGG REST API."""
    print(f"  Mapping {min(len(gene_symbols), max_genes)} genes to KEGG pathways...")
    
    pathway_counts = {}  # pathway_id -> {name, genes, count}
    
    for symbol in gene_symbols[:max_genes]:
        # Search KEGG for gene -> pathway mapping
        try:
            # Use KEGG find to locate the gene
            url = f"{KEGG_API}/find/hsa/{symbol}"
            req = urllib.request.Request(url, headers={"User-Agent": "ElixirPipeline/1.0"})
            resp = urllib.request.urlopen(req, timeout=10)
            data = resp.read().decode("utf-8")
            
            # Parse KEGG entries (format: hsa:12345\tSYMBOL, Description)
            entries = []
            for line in data.strip().split("\n"):
                if line.strip():
                    parts = line.split("\t")
                    if len(parts) >= 2:
                        kegg_id = parts[0].strip()
                        desc = parts[1].strip()
                        # Check if the symbol matches
                        if symbol.upper() in desc.upper().split(",")[0].split("\t")[0]:
                            entries.append({"kegg_id": kegg_id, "desc": desc})
            
            if not entries:
                continue
            
            # Use first matching entry
            kegg_id = entries[0]["kegg_id"]
            
            # Get pathways for this KEGG gene ID
            url2 = f"{KEGG_API}/link/pathway/{kegg_id}"
            req2 = urllib.request.Request(url2, headers={"User-Agent": "ElixirPipeline/1.0"})
            resp2 = urllib.request.urlopen(req2, timeout=10)
            data2 = resp2.read().decode("utf-8")
            
            for line in data2.strip().split("\n"):
                if line.strip():
                    parts2 = line.split("\t")
                    if len(parts2) >= 2:
                        pw_id = parts2[1].strip()
                        if pw_id.startswith("path:"):
                            pw_id_clean = pw_id.replace("path:", "")
                            if pw_id_clean not in pathway_counts:
                                # Get pathway name
                                pathway_counts[pw_id_clean] = {
                                    "kegg_id": pw_id_clean,
                                    "genes": [],
                                    "gene_count": 0,
                                }
                            if symbol not in pathway_counts[pw_id_clean]["genes"]:
                                pathway_counts[pw_id_clean]["genes"].append(symbol)
                                pathway_counts[pw_id_clean]["gene_count"] += 1
            
        except Exception as e:
            print(f"    KEGG lookup failed for {symbol}: {str(e)[:60]}")
            continue
        
        time.sleep(0.3)  # Rate limiting
    
    # Get pathway names
    pathways = list(pathway_counts.keys())
    if pathways:
        try:
            url3 = f"{KEGG_API}/list/pathway/hsa"
            req3 = urllib.request.Request(url3, headers={"User-Agent": "ElixirPipeline/1.0"})
            resp3 = urllib.request.urlopen(req3, timeout=15)
            data3 = resp3.read().decode("utf-8")
            
            pathway_names = {}
            for line in data3.strip().split("\n"):
                parts3 = line.split("\t")
                if len(parts3) >= 2:
                    pid = parts3[0].strip().replace("path:", "")
                    pname = parts3[1].strip()
                    pathway_names[pid] = pname
            
            for pid in pathway_counts:
                pathway_counts[pid]["name"] = pathway_names.get(pid, "Unknown")
        except Exception as e:
            print(f"  Could not fetch pathway names: {str(e)[:60]}")
            for pid in pathway_counts:
                pathway_counts[pid]["name"] = "Unknown"
    
    # Sort by gene count (enrichment)
    ranked = sorted(pathway_counts.values(), key=lambda x: x["gene_count"], reverse=True)
    return ranked

def combine_with_literature_pathways(stage1_data, kegg_pathways):
    """Combine KEGG pathway results with literature-extracted pathways from Stage 1."""
    lit_pathways = set(stage1_data.get("all_pathways", []))
    
    # Map literature pathways to KEGG pathways where possible
    pathway_mapping = {
        "mTOR": "hsa04150",
        "SIRT": "hsa04213",
        "sirtuin": "hsa04213",
        "Nrf2": "hsa02024",  # Keap1-Nrf2
        "Wnt": "hsa04310",
        "apoptosis": "hsa04210",
        "autophagy": "hsa04140",
        "p53": "hsa04215",
        "cell cycle": "hsa04110",
        "oxidative stress": "hsa02024",
        "mitochondrial": "hsa04932",
        "metabolic": "hsa01100",
        "inflammation": "hsa05323",
        "immune": "hsa05322",
        "telomere": "hsa04213",
        "ERK": "hsa04010",
    }
    
    # Add literature pathways not in KEGG results
    for lit_pw in lit_pathways:
        kegg_id = pathway_mapping.get(lit_pw)
        if kegg_id:
            # Check if already in KEGG results
            existing = [p for p in kegg_pathways if p["kegg_id"] == kegg_id]
            if not existing:
                kegg_pathways.append({
                    "kegg_id": kegg_id,
                    "name": f"Literature-derived: {lit_pw}",
                    "genes": [],
                    "gene_count": 0,
                    "source": "literature",
                })
    
    return kegg_pathways

def main():
    parser = argparse.ArgumentParser(description="Stage 2: Pathway Decomposition")
    parser.add_argument("--disease", type=str, default="aging")
    parser.add_argument("--input", type=str, default="runs/stage1_aging.json")
    parser.add_argument("--output", type=str, default=None)
    parser.add_argument("--max_targets", type=int, default=50)
    parser.add_argument("--max_genes_kegg", type=int, default=20)
    args = parser.parse_args()
    
    output_file = args.output or f"runs/stage2_{args.disease.lower().replace(' ', '_')}.json"
    
    print(f"\n{'='*60}")
    print(f"Stage 2: Pathway Decomposition for '{args.disease}'")
    print(f"{'='*60}\n")
    
    # 1. Load Stage 1 results
    print(f"Loading Stage 1 results from {args.input}...")
    with open(args.input) as f:
        stage1_data = json.load(f)
    print(f"  {stage1_data['n_unique_genes']} genes, {stage1_data['n_unique_pathways']} pathways from literature")
    
    # 2. Search for disease in Open Targets
    print(f"\nSearching Open Targets for '{args.disease}'...")
    disease_hit = search_disease_in_open_targets(args.disease)
    
    if disease_hit:
        disease_id = disease_hit["id"]
        disease_name = disease_hit["name"]
        print(f"  Using: {disease_name} ({disease_id})")
        
        # 3. Get disease-target associations
        print(f"\nFetching top {args.max_targets} disease-target associations...")
        associations = get_disease_associations(disease_id, args.max_targets)
        
        print(f"\n  Top 10 targets by score:")
        for a in associations[:10]:
            print(f"    {a['symbol']:10s} score={a['score']:.4f}  {a['name'][:50]}")
    else:
        print("  Could not find disease in Open Targets. Using literature genes only.")
        associations = []
        disease_id = "unknown"
        disease_name = args.disease
    
    # 4. Map top targets to KEGG pathways
    # Use both Open Targets genes and literature genes
    ot_genes = [a["symbol"] for a in associations if a["symbol"]]
    lit_genes = stage1_data.get("all_genes", [])
    # Filter to plausible gene symbols (2-6 chars, uppercase)
    lit_genes_filtered = [g for g in lit_genes if 2 <= len(g) <= 6 and g.isalpha() and g == g.upper() and g not in {"CNS", "WRN", "APOE"}]
    
    all_genes = list(set(ot_genes + lit_genes_filtered))[:args.max_genes_kegg]
    print(f"\nMapping {len(all_genes)} genes to KEGG pathways...")
    print(f"  Genes: {all_genes[:20]}")
    
    kegg_pathways = map_kegg_pathways(all_genes, max_genes=args.max_genes_kegg)
    print(f"\n  Found {len(kegg_pathways)} KEGG pathways")
    for pw in kegg_pathways[:15]:
        print(f"    {pw.get('kegg_id', '?'):10s} genes={pw['gene_count']:2d}  {pw.get('name', 'Unknown')[:50]}")
    
    # 5. Combine with literature pathways
    kegg_pathways = combine_with_literature_pathways(stage1_data, kegg_pathways)
    
    # 6. Compute enrichment scores (simple: gene_count / total_genes)
    total_genes = len(all_genes)
    for pw in kegg_pathways:
        pw["enrichment_score"] = pw["gene_count"] / max(total_genes, 1)
        pw["source"] = pw.get("source", "kegg")
    
    # Sort by enrichment score
    kegg_pathways.sort(key=lambda x: (x["enrichment_score"], x["gene_count"]), reverse=True)
    
    # 7. Save output
    output = {
        "version": VERSION,
        "seed": SEED,
        "disease": args.disease,
        "open_targets_disease_id": disease_id,
        "open_targets_disease_name": disease_name,
        "n_targets_from_open_targets": len(associations),
        "n_genes_mapped_to_kegg": len(all_genes),
        "n_pathways_identified": len(kegg_pathways),
        "top_targets": associations[:20],
        "ranked_pathways": kegg_pathways,
    }
    
    with open(output_file, "w") as f:
        json.dump(output, f, indent=2)
    
    print(f"\n{'='*60}")
    print(f"Stage 2 Complete: {len(kegg_pathways)} pathways identified")
    print(f"  {len(associations)} targets from Open Targets")
    print(f"  {len(all_genes)} genes mapped to KEGG")
    print(f"Results saved to {output_file}")
    print(f"{'='*60}")

if __name__ == "__main__":
    main()