# Elixir V2 Plan: Disease-Specific Agentic AI Drug Discovery — Breast Cancer (BRCA)

## Overview

V2 pivots from the disease-agnostic literature-only V1 to a **disease-specific, raw-data-driven, AI-agent-coordinated pipeline** targeting **Breast Cancer (BRCA)**. The pipeline integrates multi-omic raw data (RNA-seq, miRNA, methylation, CNV, clinical, imaging) with AI-ranked literature, pathway analysis, target prioritization, molecular docking, ADMET prediction, and retrosynthesis — all orchestrated by an AI agent.

---

## Why Breast Cancer?

### Selection Criteria

| Criterion | Breast Cancer (BRCA) | Alzheimer's (ADNI) | Lung Cancer (LUAD) |
|---|---|---|---|
| **Raw data availability** | ✅ ~1,098 patients, 7 data types, open download | ⚠️ Requires application/approval | ✅ ~500 patients, similar to BRCA |
| **Open Targets coverage** | ✅ Extensive (EFO_0003869, 1000s of associations) | ⚠️ Moderate | ✅ Good |
| **Multi-omic data** | ✅ RNA-seq, miRNA-seq, methylation, CNV, clinical, SNP | ⚠️ Genomics + imaging, limited transcriptomics | ✅ RNA-seq, CNV, methylation |
| **Imaging data** | ✅ TCIA: radiology (MRI, mammography, CT) | ✅ MRI, PET (but access-restricted) | ✅ CT scans via TCIA |
| **Research base** | ✅ Largest in oncology (~500K+ papers on PubMed) | ✅ Large but more fragmented | ✅ Large |
| **Data access barriers** | ✅ None — GDC portal open download | ❌ Requires application + ethics approval | ✅ None |
| **Clinical translation precedent** | ✅ Many FDA-approved targeted therapies | ⚠️ Limited successful trials | ✅ Growing |

**Decision: Breast Cancer (BRCA)** — maximally accessible raw data, strongest Open Targets coverage, largest research corpus, no access barriers, proven drug discovery precedent.

---

## V2 Architecture: AI-Agent-Coordinated Pipeline

### Design Philosophy

V2 is not a monolithic script — it is a **modular toolkit of independent tools** controlled by an AI agent (like Omega itself). Each stage is a standalone tool with a well-defined input/output contract. The AI agent coordinates:

1. **Decomposition** — breaks the research question into sub-tasks
2. **Tool selection** — picks the right tool for each sub-task
3. **Execution** — calls tools with appropriate parameters
4. **Synthesis** — merges outputs across stages into coherent insights
5. **Iteration** — loops back to refine based on results

### AI Model Integration

V2 includes a pluggable LLM API layer (`src/ai_client.py`) supporting:
- **OpenAI** (GPT-4o, GPT-4-mini)
- **Anthropic** (Claude 3.5 Sonnet, Claude 3 Opus)
- **Any OpenAI-compatible endpoint** (vLLM, LM Studio, Ollama, etc.)

The AI client is used for:
- Literature relation extraction (Stage 1)
- Research paper ranking and filtering (Stage 1 funnel)
- Cross-omics correlation synthesis (Stage 2)
- Target prioritization reasoning (Stage 3)
- Result interpretation and narrative generation (Stages 4-6)

---

## Pipeline Stages

### Stage 0: Raw Data Acquisition & Preprocessing

**Goal:** Download and preprocess TCGA BRCA multi-omic data.

**Data sources:**
- **GDC Portal** (https://portal.gdc.cancer.gov/): RNA-seq (HTSeq-Counts, FPKM), miRNA-seq, DNA methylation (450K), CNV (Affymetix SNP6), clinical data
- **TCIA** (https://www.cancerimagingarchive.net/): Radiology imaging (MRI, CT, mammography) in DICOM format
- **GEO** (https://www.ncbi.nlm.nih.gov/geo/): Independent validation cohorts (e.g., METABRIC)

**Tool: `src/stage0_data_acquisition.py`**
- Downloads TCGA BRCA data via GDC API
- Preprocesses RNA-seq: quality filter, normalization (DESeq2-compatible counts)
- Preprocesses methylation: beta-value to M-value, probe filtering
- Preprocesses CNV: segment-level copy number
- Downloads clinical metadata (survival, subtype, treatment response)
- Optionally downloads TCIA imaging metadata
- Output: `runs/stage0_brca_data/` with processed matrices + metadata

### Stage 1: Literature Funnel with AI Ranking

**Goal:** Retrieve, filter, rank, and parse breast cancer research papers into a structured knowledge graph.

**Improvement over V1:** V1 used keyword search + regex on ~30 papers. V2 uses:
1. **Broad retrieval** — NCBI E-utilities + Semantic Scholar (target: 500+ papers)
2. **AI-powered filtering funnel** — LLM agent ranks papers by relevance:
   - Round 1: Title/abstract screening (remove non-breast cancer, non-molecular)
   - Round 2: Full-text relevance scoring (keep only papers contributing to target identification)
   - Round 3: Relation extraction (disease→gene→pathway→target graph)
3. **Knowledge graph construction** — Neo4j-compatible graph export

**Tool: `src/stage1_literature_v2.py`**
- Input: disease name ("breast cancer")
- Uses AI client for ranking and extraction
- Output: `runs/stage1_brca_literature.json` (ranked papers + knowledge graph)

### Stage 2: Multi-Omic Differential Expression & Pathway Analysis

**Goal:** Identify differentially expressed genes (DEGs) from TCGA RNA-seq and correlate with literature-derived targets.

**Improvement over V1:** V1 used only Open Targets API. V2 integrates:
1. **Differential expression** — DESeq2-style analysis (tumor vs normal)
2. **Biomarker correlation** — correlate DEGs with clinical outcomes (survival, subtype, treatment response)
3. **Multi-omic integration** — overlay methylation, CNV, miRNA with DEGs
4. **Pathway enrichment** — KEGG/Reactome + GO enrichment on DEGs
5. **Literature cross-reference** — compare DEG list with Stage 1 knowledge graph

**Tool: `src/stage2_multiomics_v2.py`**
- Input: `runs/stage0_brca_data/`, `runs/stage1_brca_literature.json`
- Output: `runs/stage2_brca_multiomics.json` (ranked pathways + DEGs + biomarkers)

### Stage 3: Druggable Target Prioritization

**Goal:** Rank targets by integrating multi-omic evidence, literature, and druggability.

**Improvement over V1:** V1 used Open Targets + ChEMBL. V2 adds:
1. **Multi-omics evidence scoring** — DEG fold change + survival correlation + CNV amplification + methylation silencing
2. **Literature evidence weight** — from AI-ranked knowledge graph
3. **Open Targets tractability** — antibody, small molecule, PROTeolysis-TArgeting Chimera (PROTAC)
4. **ChEMBL bioactivity** — known active compounds, IC50 distribution
5. **DrugBank repurposing** — existing drugs for non-oncology indications
6. **AI reasoning** — LLM synthesizes multi-source evidence into ranked recommendation

**Tool: `src/stage3_targets_v2.py`**
- Input: `runs/stage2_brca_multiomics.json`, `runs/stage1_brca_literature.json`
- Output: `runs/stage3_brca_targets.json` (ranked druggable targets)

### Stage 4: Molecular Design & Virtual Screening

**Goal:** Dock candidate molecules against prioritized targets.

**Improvement over V1:** V1 used AutoDock Vina with heuristic fallback. V2 uses:
1. **GNINA** — CNN-based docking + rescoring (better than Vina alone)
2. **AutoDock Vina** as baseline comparator
3. **RDKit** for conformer generation and property filtering
4. **Multi-target screening** — top 3-5 targets, not just 1
5. **Known + novel compounds** — ChEMBL bioactives + RDKit analog generation

**Tool: `src/stage4_screening_v2.py`**
- Input: `runs/stage3_brca_targets.json`
- Output: `runs/stage4_brca_screening.json` (docked compounds with scores)

### Stage 5: ADMET Prediction

**Goal:** True deep-learning ADMET predictions.

**Improvement over V1:** V1 used RDKit proxy. V2 uses:
1. **ADMET-AI** (chemprop-based) — deep learning predictions for:
   - Solubility (LogS)
   - BBB permeability
   - hERG inhibition
   - AMES mutagenicity
   - Hepatotoxicity
   - CYP inhibition (3A4, 2D6, 1A2, 2C9)
   - Clearance, half-life
2. **RDKit physicochemical** — MW, LogP, HBD, HBA, TPSA, QED
3. **Safety filter** — multi-criterion pass/fail with thresholds

**Tool: `src/stage5_admet_v2.py`**
- Input: `runs/stage4_brca_screening.json`
- Output: `runs/stage5_brca_admet.json` (ADMET profiles + pass/fail)

### Stage 6: Retrosynthesis & Synthesis Feasibility

**Goal:** Full retrosynthetic route prediction.

**Improvement over V1:** V1 used BRICS decomposition + SA score. V2 uses:
1. **AiZynthFinder** (AstraZeneca, pip install aizynthfinder) — full retrosynthesis routes
   - One-step model: identifies immediate precursors
   - Multi-step model: complete synthesis tree
   - Templates: reaction template-based disconnections
   - Stock availability: commercial building block availability
2. **SA Score** — synthetic accessibility scoring
3. **Route scoring** — step count, yield estimate, starting material cost, overall feasibility

**Tool: `src/stage6_synthesis_v2.py`**
- Input: `runs/stage5_brca_admet.json`
- Output: `runs/stage6_brca_synthesis.json` (synthesis routes + final ranked candidates)

### Stage 7: Cross-Omics Correlation & Biological Validation

**Goal:** Validate computational predictions against raw biological data.

**New in V2:**
1. **Expression validation** — do top hits' target genes show differential expression?
2. **Survival correlation** — do target genes correlate with patient outcomes?
3. **Subtype specificity** — are hits specific to any breast cancer subtype (luminal, HER2+, basal, Claudin-low)?
4. **Imaging correlation** — correlate gene expression with imaging features (radiomics)
5. **Biomarker panel** — propose minimal gene panel for patient stratification

**Tool: `src/stage7_validation.py`**
- Input: all prior stage outputs
- Output: `runs/stage7_brca_validation.json`

---

## AI Agent Coordination Layer

### Omega Agent Instructions

The pipeline is designed to be run by an AI agent (like Omega). The `src/agent_config.yaml` defines:

```yaml
project: elixir-v2
disease: breast_cancer
ai_model:
  provider: openai  # or anthropic, or custom endpoint
  model: gpt-4o
  api_key_env: OPENAI_API_KEY  # or ANTHROPIC_API_KEY
  base_url: null  # set for custom endpoints (vLLM, Ollama, etc.)

stages:
  - name: stage0_data_acquisition
    tool: src/stage0_data_acquisition.py
    depends_on: []
  - name: stage1_literature
    tool: src/stage1_literature_v2.py
    depends_on: [stage0_data_acquisition]
  - name: stage2_multiomics
    tool: src/stage2_multiomics_v2.py
    depends_on: [stage0_data_acquisition, stage1_literature]
  - name: stage3_targets
    tool: src/stage3_targets_v2.py
    depends_on: [stage2_multiomics, stage1_literature]
  - name: stage4_screening
    tool: src/stage4_screening_v2.py
    depends_on: [stage3_targets]
  - name: stage5_admet
    tool: src/stage5_admet_v2.py
    depends_on: [stage4_screening]
  - name: stage6_synthesis
    tool: src/stage6_synthesis_v2.py
    depends_on: [stage5_admet]
  - name: stage7_validation
    tool: src/stage7_validation.py
    depends_on: [stage0_data_acquisition, stage2_multiomics, stage3_targets, stage6_synthesis]

stop_conditions:
  - if stage0 downloads fail → switch to GEO bulk RNA-seq
  - if AiZynthFinder models unavailable → fallback to BRICS + SA Score (V1 method)
  - if GNINA unavailable → fallback to AutoDock Vina only
  - if any stage produces 0 results → debug and retry with alternative parameters
```

### How to Run with Omega

1. **Set AI model API key:**
   ```bash
   export OPENAI_API_KEY="sk-..."
   # or
   export ANTHROPIC_API_KEY="sk-ant-..."
   # or for custom endpoint:
   export OPENAI_API_KEY="your-key"
   export OPENAI_BASE_URL="http://localhost:11434/v1"  # Ollama
   ```

2. **Run individual stage:**
   ```bash
   cd <elixir_dir>
   python src/stage0_data_acquisition.py --disease breast_cancer
   ```

3. **Run full pipeline:**
   ```bash
   python src/run_pipeline.py --config src/agent_config.yaml --disease breast_cancer
   ```

4. **Omega agent coordination:**
   Omega reads `agent_config.yaml`, executes stages in dependency order, uses AI client for:
   - Literature ranking and filtering
   - Relation extraction
   - Cross-stage synthesis
   - Result interpretation
   - Error handling and retry logic

---

## Tool Installation (V2)

```bash
# Core
pip install rdkit-pypi biopython requests pandas numpy scipy

# AI models
pip install openai anthropic

# Docking
pip install vina  # AutoDock Vina
# GNINA: Docker or conda install -c conda-forge gnina
conda install -c bioconda gnina

# ADMET
pip install chemprop  # ADMET-AI base
# ADMET-AI models: download from https://github.com/swansonk14/chemprop

# Retrosynthesis
pip install aizynthfinder  # AstraZeneca
aizynthfinder-download-models  # or: python -m aizynthfinder.utils.download_model

# Bioinformatics
pip install bioconda pygsea  # GSEA
# DESeq2: R package, or use Python equivalent (pydeseq2)
pip install pydeseq2
```

---

## V2 Milestones

### M1 — Infrastructure & Data (Week 1)
- [ ] Write `src/ai_client.py` — pluggable LLM API layer
- [ ] Write `src/agent_config.yaml` — pipeline configuration
- [ ] Write `src/stage0_data_acquisition.py` — TCGA BRCA download
- [ ] Run Stage 0 — download BRCA data
- [ ] Checkpoint: user confirms data quality

### M2 — Literature Funnel (Week 1-2)
- [ ] Write `src/stage1_literature_v2.py` — AI-ranked literature funnel
- [ ] Run Stage 1 — 500+ papers → filtered knowledge graph
- [ ] Checkpoint: user reviews literature funnel

### M3 — Multi-Omic Analysis (Week 2-3)
- [ ] Write `src/stage2_multiomics_v2.py` — DEG + pathway + biomarker
- [ ] Run Stage 2 — TCGA BRCA analysis
- [ ] Write `src/stage3_targets_v2.py` — druggable target ranking
- [ ] Run Stage 3
- [ ] Checkpoint: user reviews targets

### M4 — Chemistry Pipeline (Week 3-4)
- [ ] Install GNINA, ADMET-AI, AiZynthFinder
- [ ] Write `src/stage4_screening_v2.py` — GNINA docking
- [ ] Write `src/stage5_admet_v2.py` — ADMET-AI predictions
- [ ] Write `src/stage6_synthesis_v2.py` — AiZynthFinder retrosynthesis
- [ ] Run Stages 4-6
- [ ] Checkpoint: user reviews chemistry results

### M5 — Biological Validation (Week 4-5)
- [ ] Write `src/stage7_validation.py` — cross-omics correlation
- [ ] Run Stage 7
- [ ] Write final results and conclusions
- [ ] Checkpoint: user reviews full pipeline

### M6 — Complete
- [ ] Push V2 to GitHub
- [ ] Tag release v2.0
- [ ] Complete research

---

## Key Differences: V1 vs V2

| Aspect | V1 | V2 |
|---|---|---|
| **Disease** | Aging (generic) | Breast Cancer (specific) |
| **Data source** | Literature only | Raw TCGA multi-omic + literature |
| **Literature** | 30 papers, keyword search | 500+ papers, AI-ranked funnel |
| **DEGs** | None | TCGA RNA-seq differential expression |
| **Biomarkers** | None | Survival, subtype, multi-omic correlation |
| **Imaging** | None | TCIA radiology correlation |
| **Docking** | AutoDock Vina (heuristic fallback) | GNINA (CNN scoring) + Vina |
| **ADMET** | RDKit proxy | ADMET-AI (chemprop deep learning) |
| **Synthesis** | BRICS + SA Score | AiZynthFinder full retrosynthesis |
| **AI integration** | None | Pluggable LLM API (OpenAI/Anthropic/custom) |
| **Agent coordination** | None | Omega agent + agent_config.yaml |
| **Validation** | None | Cross-omics biological validation |

---

## Questions for User (Before Proceeding)

1. **AI Model:** Which LLM should be the default? OpenAI GPT-4o, Anthropic Claude 3.5 Sonnet, or a local model via Ollama?
2. **Data scope:** Download all TCGA BRCA data types, or focus on RNA-seq + clinical first?
3. **Imaging:** Include TCIA imaging data in the initial run, or defer to a later iteration?
4. **GitHub:** Should I push to the existing repo (pderp/elixir) or create a new V2 branch/repo?
5. **Compute:** Is there a GPU available? GNINA and ADMET-AI benefit from GPU but can run on CPU.
6. **Disease confirmation:** Are you happy with Breast Cancer (BRCA) as the V2 target, or would you prefer a different cancer subtype?