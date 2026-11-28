#!/usr/bin/env python3
"""
Stage 1: Literature Review Prototype
Given a disease problem statement (e.g., "aging"), use NCBI E-utilities + Semantic Scholar API
to search PubMed, retrieve abstracts, and extract disease-gene-pathway-target relations
into structured JSON.

Usage: python src/stage1_literature.py --disease "aging"
"""

import argparse
import json
import time
import re
import sys
import urllib.request
import urllib.parse
import urllib.error

# Seed and version for reproducibility
SEED = 42
VERSION = "1.0"

# === NCBI E-utilities ===
NCBI_ESEARCH = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi"
NCBI_EFETCH = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi"
NCBI_ESUMMARY = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi"

# === Semantic Scholar ===
S2_SEARCH = "https://api.semanticscholar.org/graph/v1/paper/search"
S2_DETAILS = "https://api.semanticscholar.org/graph/v1/paper"

def api_get(url, params=None, timeout=15):
    """Make a GET request with params and return parsed JSON or None."""
    if params:
        url = url + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": "ElixirPipeline/1.0"})
    try:
        resp = urllib.request.urlopen(req, timeout=timeout)
        data = resp.read().decode("utf-8")
        return json.loads(data) if data else None
    except urllib.error.HTTPError as e:
        print(f"  HTTP {e.code} from {url[:80]}")
        return None
    except Exception as e:
        print(f"  Error: {str(e)[:100]} from {url[:80]}")
        return None

def search_pubmed(disease, max_results=50):
    """Search PubMed via NCBI E-utilities for papers about the disease."""
    print(f"Searching PubMed for '{disease}'...")
    params = {
        "db": "pubmed",
        "term": f"({disease}[Title/Abstract]) AND (drug OR therapeutic OR target OR gene)",
        "retmax": max_results,
        "retmode": "json",
        "sort": "relevance",
    }
    result = api_get(NCBI_ESEARCH, params)
    if not result or "esearchresult" not in result:
        print("  No results from PubMed search")
        return []
    
    ids = result["esearchresult"].get("idlist", [])
    count = result["esearchresult"].get("count", "0")
    print(f"  Found {count} papers, retrieving {len(ids)} abstracts")
    return ids

def fetch_pubmed_abstracts(pmids, batch_size=20):
    """Fetch abstracts for given PubMed IDs."""
    abstracts = []
    for i in range(0, len(pmids), batch_size):
        batch = pmids[i:i+batch_size]
        params = {
            "db": "pubmed",
            "id": ",".join(batch),
            "rettype": "abstract",
            "retmode": "xml",
        }
        url = NCBI_EFETCH + "?" + urllib.parse.urlencode(params)
        req = urllib.request.Request(url, headers={"User-Agent": "ElixirPipeline/1.0"})
        try:
            resp = urllib.request.urlopen(req, timeout=30)
            data = resp.read().decode("utf-8")
            # Parse abstract text from XML
            # Simple regex-based extraction of AbstractText
            abstract_matches = re.findall(r'<AbstractText[^>]*>(.*?)</AbstractText>', data, re.DOTALL)
            title_matches = re.findall(r'<ArticleTitle>(.*?)</ArticleTitle>', data, re.DOTALL)
            
            for j, abs_text in enumerate(abstract_matches):
                # Strip XML tags
                clean = re.sub(r'<[^>]+>', '', abs_text).strip()
                title = ""
                if j < len(title_matches):
                    title = re.sub(r'<[^>]+>', '', title_matches[j]).strip()
                pmid = batch[j] if j < len(batch) else ""
                if clean:
                    abstracts.append({
                        "pmid": pmid,
                        "title": title,
                        "abstract": clean,
                    })
        except Exception as e:
            print(f"  Error fetching batch: {str(e)[:80]}")
        time.sleep(0.5)  # Rate limiting
    return abstracts

def search_semantic_scholar(disease, limit=20):
    """Search Semantic Scholar for papers about the disease."""
    print(f"Searching Semantic Scholar for '{disease}'...")
    params = {
        "query": f"{disease} drug target gene pathway therapeutic",
        "limit": limit,
        "fields": "title,abstract,externalIds,year",
    }
    result = api_get(S2_SEARCH, params)
    if not result or "data" not in result:
        print("  No results from Semantic Scholar")
        return []
    
    papers = result["data"]
    print(f"  Found {len(papers)} papers from Semantic Scholar")
    abstracts = []
    for p in papers:
        abstract = p.get("abstract", "")
        title = p.get("title", "")
        if abstract and len(abstract) > 50:
            ext_ids = p.get("externalIds", {})
            pmid = ext_ids.get("PubMed", "")
            abstracts.append({
                "pmid": pmid,
                "title": title,
                "abstract": abstract,
                "year": p.get("year"),
                "source": "semantic_scholar",
            })
    return abstracts

# === Relation Extraction (rule-based) ===
# Known gene/protein patterns
GENE_PATTERN = re.compile(
    r'\b([A-Z][A-Za-z0-9\-]{1,15})\b(?:\s+(?:gene|protein|kinase|receptor|enzyme|factor|pathway))',
    re.IGNORECASE
)

# Disease mentions
DISEASE_KEYWORDS = {
    "aging": ["aging", "ageing", "senescence", "longevity", "lifespan", "age-related"],
    "cancer": ["cancer", "tumor", "tumour", "oncology", "carcinoma", "neoplasm"],
    "alzheimer": ["alzheimer", "dementia", "neurodegenerative"],
}

# Pathway keywords
PATHWAY_KEYWORDS = [
    "mTOR", "AMPK", "sirtuin", "SIRT", "insulin signaling", "IGF-1",
    "Wnt", "NF-kB", "Nrf2", "autophagy", "apoptosis", "p53",
    "cell cycle", "DNA repair", "oxidative stress", "telomere",
    "PI3K", "AKT", "MAPK", "ERK", "JNK", "p38",
    "Wnt/beta-catenin", "TGF-beta", "Notch", "Hedgehog",
    "mitochondrial", "metabolic", "inflammation", "immune",
]

# Target/drug keywords
TARGET_KEYWORDS = [
    "inhibitor", "activator", "agonist", "antagonist", "modulator",
    "drug", "compound", "therapeutic", "clinical trial",
    "small molecule", "biologic", "antibody",
]

def extract_relations(abstracts, disease):
    """Extract disease-gene-pathway-target relations from abstracts."""
    disease_kw = DISEASE_KEYWORDS.get(disease.lower(), [disease.lower()])
    
    relations = []
    for abs_data in abstracts:
        text = (abs_data.get("title", "") + " " + abs_data.get("abstract", "")).lower()
        
        # Check if disease is mentioned
        has_disease = any(kw in text for kw in disease_kw)
        if not has_disease:
            continue
        
        # Extract pathways mentioned
        found_pathways = []
        for pw in PATHWAY_KEYWORDS:
            if pw.lower() in text:
                found_pathways.append(pw)
        
        # Extract targets/drug mentions
        found_targets = []
        for tk in TARGET_KEYWORDS:
            if tk in text:
                found_targets.append(tk)
        
        # Extract potential gene names (simple heuristic)
        found_genes = set()
        for m in GENE_PATTERN.finditer(abs_data.get("abstract", "")):
            gene = m.group(1)
            # Filter common English words
            if gene.lower() not in {"the", "and", "for", "are", "but", "not", "you", "all",
                                      "can", "had", "her", "was", "one", "our", "out", "day",
                                      "use", "these", "this", "that", "with", "from", "have",
                                      "they", "been", "more", "some", "what", "when", "which",
                                      "each", "both", "such", "than", "also", "may", "might",
                                      "could", "would", "should", "must", "might", "shall",
                                      "between", "during", "through", "after", "before",
                                      "while", "where", "whether", "however", "therefore",
                                      "thus", "hence", "since", "because", "although",
                                      "though", "unless", "until", "among", "within",
                                      "without", "across", "along", "around", "behind",
                                      "below", "above", "under", "over", "into", "onto",
                                      "upon", "toward", "towards", "away", "back",
                                      "there", "where", "here", "why", "how", "who",
                                      "most", "many", "much", "very", "only", "just",
                                      "even", "still", "yet", "now", "then", "once"}:
                found_genes.add(gene)
        
        if found_pathways or found_genes or found_targets:
            relations.append({
                "pmid": abs_data.get("pmid", ""),
                "title": abs_data.get("title", ""),
                "disease": disease,
                "genes": list(found_genes)[:10],
                "pathways": found_pathways,
                "targets": found_targets,
                "source": abs_data.get("source", "pubmed"),
            })
    
    return relations

def main():
    parser = argparse.ArgumentParser(description="Stage 1: Literature Review for drug discovery pipeline")
    parser.add_argument("--disease", type=str, default="aging", help="Disease to search for")
    parser.add_argument("--max_pubmed", type=int, default=50, help="Max PubMed results")
    parser.add_argument("--max_s2", type=int, default=20, help="Max Semantic Scholar results")
    parser.add_argument("--output", type=str, default=None, help="Output file path")
    args = parser.parse_args()
    
    disease = args.disease
    output_file = args.output or f"runs/stage1_{disease.lower().replace(' ', '_')}.json"
    
    print(f"\n{'='*60}")
    print(f"Stage 1: Literature Review for '{disease}'")
    print(f"{'='*60}\n")
    
    # 1. Search PubMed
    pmids = search_pubmed(disease, max_results=args.max_pubmed)
    pubmed_abstracts = []
    if pmids:
        pubmed_abstracts = fetch_pubmed_abstracts(pmids)
        print(f"  Retrieved {len(pubmed_abstracts)} abstracts from PubMed")
    
    # 2. Search Semantic Scholar
    s2_abstracts = search_semantic_scholar(disease, limit=args.max_s2)
    
    # 3. Combine all abstracts
    all_abstracts = pubmed_abstracts + s2_abstracts
    print(f"\nTotal abstracts: {len(all_abstracts)}")
    
    # 4. Extract relations
    print("\nExtracting relations...")
    relations = extract_relations(all_abstracts, disease)
    print(f"  Extracted {len(relations)} structured relations")
    
    # 5. Aggregate unique entities
    all_genes = set()
    all_pathways = set()
    all_targets = set()
    for r in relations:
        all_genes.update(r["genes"])
        all_pathways.update(r["pathways"])
        all_targets.update(r["targets"])
    
    print(f"\nUnique entities:")
    print(f"  Genes/proteins: {len(all_genes)}")
    print(f"  Pathways: {len(all_pathways)}")
    print(f"  Target keywords: {len(all_targets)}")
    
    # 6. Save output
    output = {
        "version": VERSION,
        "seed": SEED,
        "disease": disease,
        "n_papers_searched": len(all_abstracts),
        "n_relations_extracted": len(relations),
        "n_unique_genes": len(all_genes),
        "n_unique_pathways": len(all_pathways),
        "n_unique_targets": len(all_targets),
        "all_genes": sorted(list(all_genes)),
        "all_pathways": sorted(list(all_pathways)),
        "all_targets": sorted(list(all_targets)),
        "relations": relations,
    }
    
    with open(output_file, "w") as f:
        json.dump(output, f, indent=2)
    print(f"\nResults saved to {output_file}")
    print(f"\n{'='*60}")
    print(f"Stage 1 Complete: {len(relations)} relations from {len(all_abstracts)} papers")
    print(f"{'='*60}")

if __name__ == "__main__":
    main()