# Research Plan: Disease-Agnostic Agentic AI Drug Discovery Pipeline

## Operating Rules
- Work autonomously. Make your own decisions on implementation details.
- Use `pin` to track current step between iterations.
- All file paths must be built from `(researchDir)` via `let`: e.g. `(let $d (researchDir) (strings-concat ($d "/elixir/...")))`
- Write code via `write-file`, run via `shell`. Never output code in `send`.
- Save seeds and versions in every script.
- Store metrics as JSON in `runs/`.
- Use `(research-step "elixir" "step" "result" "next")` after each milestone.
- Do NOT advance past a checkpoint until user responds.
- When to ask the user (batch questions into one message):
  - Missing credentials, access, or files
  - Ambiguous goal or success metric
  - Methodological choice that materially changes results

## Milestone A — Data Ready + Baseline

### A1 — Build the pipeline architecture document and validate tool availability
- Write `src/check_tools.py`: Script that checks which open-source tools/databases are accessible (RDKit, ChEMBL API, PubChem API, Open Targets API, DeepChem, ADMET-AI, AutoDock Vina, AiZynthFinder). Tests API endpoints, package imports, and reports availability status.
- Run: `cd <research_dir>/elixir && python src/check_tools.py`
- Save: `runs/tool_availability.json` — JSON with status of each tool/database
- `(research-step "elixir" "data-ready" "tools checked, N/M available" "call research-checkpoint")`
- `(research-checkpoint "elixir" "Tool availability assessed. Proceed to Milestone B experiments?")`
- **WAIT for user.**

## Milestone B — Experiments

### B1 — Stage 1: Literature Review Prototype
- Hypothesis: LLM agents can decompose a disease problem statement into search queries, retrieve papers, and synthesize structured knowledge
- Write `src/stage1_literature.py`: Given a disease problem statement (e.g., "cure aging"), use NCBI E-utilities + Semantic Scholar API to search PubMed, retrieve abstracts, and use an LLM to extract disease-gene-pathway-target relations into structured JSON
- Run: `cd <research_dir>/elixir && python src/stage1_literature.py --disease "aging"`
- Save: `runs/stage1_aging.json` — extracted relations (disease→gene, gene→pathway, pathway→target)
- `(research-step "elixir" "experiment-1" "N relations extracted" "next experiment")`

### B2 — Stage 2: Pathway Decomposition Prototype
- Hypothesis: Open Targets API + KEGG/Reactome can map disease genes to dysregulated pathways
- Write `src/stage2_pathways.py`: Query Open Targets API with disease name, retrieve disease-target associations with evidence scores. Map top targets to KEGG/Reactome pathways. Output ranked pathway list.
- Run: `cd <research_dir>/elixir && python src/stage2_pathways.py --disease "aging" --input runs/stage1_aging.json`
- Save: `runs/stage2_aging.json` — ranked pathways with enrichment scores
- `(research-step "elixir" "experiment-2" "N pathways identified" "next experiment")`

### B3 — Stage 3: Druggable Target Identification
- Hypothesis: Combining Open Targets tractability scores + ChEMBL bioactivity data + UniProt annotations can rank druggable targets
- Write `src/stage3_targets.py`: For each pathway-target from Stage 2, query Open Targets for tractability score, ChEMBL for known bioactive compounds, UniProt for structural info. Rank by druggability score. Check DrugBank for existing drugs (repurposing).
- Run: `cd <research_dir>/elixir && python src/stage3_targets.py --input runs/stage2_aging.json`
- Save: `runs/stage3_aging.json` — ranked druggable targets with scores
- `(research-step "elixir" "experiment-3" "N druggable targets ranked" "next experiment")`

### B4 — Stage 4: Molecular Design & Virtual Screening
- Hypothesis: RDKit + AutoDock Vina (or GNINA) can generate/filter molecules and dock them against target structures
- Write `src/stage4_screening.py`: For top targets from Stage 3, retrieve PDB structures (or predict with ESMFold). Use ChEMBL/ZINC to get known active compounds + generate analogs with RDKit. Dock with AutoDock Vina against binding site. Rank by docking score + ADMET filter.
- Run: `cd <research_dir>/elixir && python src/stage4_screening.py --input runs/stage3_aging.json --top_targets 5`
- Save: `runs/stage4_aging.json` — docked compounds with binding scores
- `(research-step "elixir" "experiment-4" "N compounds docked, M hits" "next experiment")`

### B5 — Stage 5: ADME/Toxicity Prediction
- Hypothesis: ADMET-AI + DeepChem can predict safety profiles for top compounds
- Write `src/stage5_admet.py`: For top docked compounds from Stage 4, run ADMET-AI predictions (solubility, BBB penetration, hERG, AMES, hepatotoxicity). Filter compounds that fail safety thresholds.
- Run: `cd <research_dir>/elixir && python src/stage5_admet.py --input runs/stage4_aging.json`
- Save: `runs/stage5_aging.json` — ADMET profiles per compound, pass/fail
- `(research-step "elixir" "experiment-5" "N compounds profiled, M pass safety" "next experiment")`

### B6 — Stage 6: Synthesis Feasibility Assessment
- Hypothesis: AiZynthFinder (or ASKCOS) can generate retrosynthesis routes and assess feasibility
- Write `src/stage6_synthesis.py`: For compounds passing ADMET filters, run AiZynthFinder retrosynthesis. Score routes by step count, starting material availability, estimated cost. Output final ranked drug candidates with manufacturing pathways.
- Run: `cd <research_dir>/elixir && python src/stage6_synthesis.py --input runs/stage5_aging.json`
- Save: `runs/stage6_aging.json` — final ranked candidates with synthesis routes
- `(research-step "elixir" "experiment-6" "N final candidates with routes" "write results")`

## Milestone C — Results + Conclusions

### C1 — Write results summary
- Aggregate all experiment results into `05_results.md`:
  - Pipeline architecture diagram
  - Tool availability assessment
  - Per-stage results (relations extracted, pathways identified, targets ranked, compounds docked, ADMET profiles, synthesis routes)
  - Final drug candidate list for "aging" test case
  - Gaps and bottlenecks identified
- `(research-step "elixir" "results-written" "best: X candidates" "write conclusions")`

### C2 — Write conclusions
- Write `06_conclusions.md`:
  - Feasibility assessment for disease-agnostic agentic AI drug discovery
  - Architecture recommendations for building the full pipeline
  - Key gaps (wet-lab validation, clinical translation, regulatory)
  - Comparison with PharmAgents2 and ChemCrow
  - Recommended next steps
- `(research-step "elixir" "conclusions-done" "summary" "call research-checkpoint")`
- `(research-checkpoint "elixir" "Results ready. Next iteration? Proceed?")`
- **WAIT for user.**

## Milestone D — Complete
- `(research-complete "elixir")`

## Stop/Pivot Conditions
- If critical APIs (ChEMBL, Open Targets, PubMed) are inaccessible → pivot to cached/downloaded data
- If AutoDock Vina cannot be installed → use GNINA or DiffDock as alternative
- If AiZynthFinder installation fails → use ASKCOS or IBM RXN API as alternative
- If any stage produces zero results → debug, retry with alternative parameters, or flag to user
- If user requests a different disease target → re-run stages B1-B6 with new disease parameter