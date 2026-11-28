#!/usr/bin/env python3
"""Milestone A1: Check availability of tools and APIs for Project Elixir."""
import json, importlib, subprocess, socket, urllib.request, urllib.error

results = {}

def check_pkg(name, imp=None):
    try:
        importlib.import_module(imp or name)
        return {"available": True, "type": "python_package"}
    except Exception as e:
        return {"available": False, "type": "python_package", "error": str(e)[:100]}

def check_api(name, url, timeout=5):
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "ElixirPipeline/1.0"})
        resp = urllib.request.urlopen(req, timeout=timeout)
        return {"available": True, "type": "api", "status": resp.status}
    except urllib.error.HTTPError as e:
        return {"available": True, "type": "api", "status": e.code}
    except Exception as e:
        return {"available": False, "type": "api", "error": str(e)[:100]}

# Python packages
pkgs = {"rdkit": "rdkit", "deepchem": "deepchem", "Bio": "Bio", "pandas": "pandas", "numpy": "numpy", "sklearn": "sklearn", "requests": "requests", "openpyxl": "openpyxl", "matplotlib": "matplotlib", "seaborn": "seaborn"}
for key, imp in pkgs.items():
    results[key] = check_pkg(key, imp)
    s = "OK" if results[key]["available"] else "MISSING"
    print(f"{key}: {s}")

# API endpoints
apis = {
    "chembl": "https://www.ebi.ac.uk/chembl/api/data/status.json",
    "pubchem": "https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/cids/1/property/MolecularFormula/JSON",
    "open_targets": "https://api.platform.opentargets.org/api/v4/graphql",
    "semantic_scholar": "https://api.semanticscholar.org/graph/v1/paper/search?query=cancer&limit=1",
    "ncbi": "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?db=pubmed&term=cancer&retmax=1&retmode=json",
    "uniprot": "https://rest.uniprot.org/uniprotkb/P12345.json",
    "kegg": "https://rest.kegg.jp/info/kegg",
    "pdb": "https://data.rcsb.org/rest/v1/core/entry/1CRN",
}
print("--- APIs ---")
for key, url in apis.items():
    results[key] = check_api(key, url)
    s = "OK" if results[key]["available"] else "FAIL"
    print(f"{key}: {s}")

# CLI tools
print("--- CLI ---")
for tool, cmd in [("vina", "which vina"), ("gnina", "which gnina"), ("obabel", "which obabel"), ("aizynthcli", "which aizynthcli")]:
    r = subprocess.run(cmd, shell=True, capture_output=True)
    results[tool] = {"available": r.returncode == 0, "type": "cli_tool"}
    s = "OK" if results[tool]["available"] else "MISSING"
    print(f"{tool}: {s}")

avail = sum(1 for v in results.values() if v["available"])
total = len(results)
print(f"\nSummary: {avail}/{total} available")

output = {"version": "1.1", "seed": 42, "total_checked": total, "available": avail, "missing": total - avail, "results": results}
with open("runs/tool_availability.json", "w") as f:
    json.dump(output, f, indent=2)
print("Saved to runs/tool_availability.json")
