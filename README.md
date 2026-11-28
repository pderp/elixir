# 🧬 Project Elixir — Disease-Agnostic Agentic AI Drug Discovery Pipeline

An end-to-end, disease-agnostic computational drug discovery pipeline that takes a natural-language disease problem statement (e.g., "cure aging") and autonomously:

1. **Literature Review** — Searches PubMed & Semantic Scholar, extracts disease→gene→pathway→target relations
2. **Pathway Decomposition** — Maps disease genes to dysregulated KEGG/Reactome pathways via Open Targets
3. **Druggable Target Identification** — Ranks targets by tractability (Open Targets), bioactivity (ChEMBL), structural info (UniProt)
4. **Molecular Design & Virtual Screening** — Retrieves/generates compounds, docks against target structures (AutoDock Vina/GNINA)
5. **ADME/Toxicity Prediction** — Predicts solubility, BBB, hERG, AMES, hepatotoxicity (ADMET-AI/DeepChem)
6. **Synthesis Feasibility** — Generates retrosynthesis routes & scores feasibility (AiZynthFinder/ASKCOS)

## 🚀 Quick Start

### Prerequisites

- Python 3.8+
- `pip` package manager
- Internet access (for API calls to ChEMBL, Open Targets, UniProt, PubMed, etc.)

### Installation

```bash
git clone https://github.com/pderp/elixir.git
cd elixir
pip install -r requirements.txt
```

### Run the Pipeline

```bash
# Step 0: Check tool availability (RDKit, ChEMBL, Open Targets, etc.)
python src/check_tools.py

# Step 1: Literature review — extract disease→gene→pathway relations
python src/stage1_literature.py --disease "aging"

# Step 2: Pathway decomposition — map genes to KEGG pathways
python src/stage2_pathways.py --disease "aging" --input runs/stage1_aging.json

# Step 3: Druggable target identification — rank targets
python src/stage3_targets.py --input runs/stage2_aging.json

# Step 4: Molecular design & virtual screening (coming soon)
# python src/stage4_screening.py --input runs/stage3_aging.json --top_targets 5

# Step 5: ADME/Toxicity prediction (coming soon)
# python src/stage5_admet.py --input runs/stage4_aging.json

# Step 6: Synthesis feasibility (coming soon)
# python src/stage6_synthesis.py --input runs/stage5_aging.json
```

### Run All Stages

```bash
# Run stages 0–3 sequentially for "aging"
python src/check_tools.py && \
python src/stage1_literature.py --disease "aging" && \
python src/stage2_pathways.py --disease "aging" --input runs/stage1_aging.json && \
python src/stage3_targets.py --input runs/stage2_aging.json
```

## 📁 Project Structure

```
elixir/
├── README.md                  # This file
├── requirements.txt           # Python dependencies
├── 00_problem.md              # Research problem statement
├── 01_theory.md               # Theoretical background
├── 02_plan.md                 # Detailed research plan
├── src/
│   ├── check_tools.py         # Tool availability checker
│   ├── stage1_literature.py   # Literature review agent
│   ├── stage2_pathways.py     # Pathway decomposition
│   ├── stage3_targets.py      # Druggable target identification
│   ├── stage4_screening.py    # Molecular design & docking (planned)
│   ├── stage5_admet.py        # ADME/toxicity prediction (planned)
│   └── stage6_synthesis.py    # Synthesis feasibility (planned)
└── runs/                      # Output results (JSON)
    ├── tool_availability.json
    ├── stage1_aging.json
    ├── stage2_aging.json
    └── stage3_aging.json
```

## 🔧 Tools & APIs Used

| Tool | Purpose | Status |
|------|---------|--------|
| RDKit | Cheminformatics toolkit | ✅ Available |
| BioPython | Bioinformatics | ✅ Available |
| ChEMBL API | Bioactivity database | ✅ Available |
| Open Targets API | Target tractability | ✅ Available |
| UniProt API | Protein structure info | ✅ Available |
| PubMed (NCBI E-utilities) | Literature search | ✅ Available |
| Semantic Scholar API | Paper search | ✅ Available |
| KEGG API | Pathway mapping | ✅ Available |
| PDB/RCSB | Protein structures | ✅ Available |
| Open Babel | Molecular conversion | ✅ Available |
| DeepChem | ML for chemistry | ❌ Not installed |
| AutoDock Vina | Molecular docking | ❌ Not installed |
| GNINA | Deep learning docking | ❌ Not installed |
| AiZynthFinder | Retrosynthesis | ❌ Not installed |

## 📊 Current Results (Aging Test Case)

### Stage 1: Literature Review
- **58 papers** searched via PubMed
- **52 relations** extracted (disease→gene, gene→pathway, pathway→target)
- **85 unique genes** identified
- **16 unique pathways** identified (mTOR, SIRT, apoptosis, autophagy, Wnt, etc.)

### Stage 2: Pathway Decomposition
- **13 pathways** mapped to KEGG
- Pathways include: mTOR, SIRT, metabolic, oxidative stress, autophagy, apoptosis, inflammation, ERK, cell cycle, telomere, immune

### Stage 3: Druggable Target Identification
- **30 targets** analyzed across all aging pathways
- Queried Open Targets for tractability, ChEMBL for bioactive compounds, UniProt for structural data
- Top targets include: MTOR, SIRT1, TP53, GSK3B, BCL2, PRKAA1, TERT, and more

## 🎯 Testing Other Diseases

The pipeline is disease-agnostic. Simply change the `--disease` parameter:

```bash
python src/stage1_literature.py --disease "Alzheimer's disease"
python src/stage2_pathways.py --disease "alzheimer" --input runs/stage1_alzheimer.json
python src/stage3_targets.py --input runs/stage2_alzheimer.json --disease "alzheimer"
```

## 📜 License

MIT License — see [LICENSE](LICENSE) file for details.

## 🤝 Contributing

This is a research project. Contributions welcome! Please open an issue or submit a PR.

## 🔗 References

- [ChEMBL](https://www.ebi.ac.uk/chembl/) — Bioactivity database
- [Open Targets](https://platform.opentargets.org/) — Target identification platform
- [UniProt](https://www.uniprot.org/) — Protein knowledgebase
- [KEGG](https://www.kegg.jp/) — Pathway database
- [RDKit](https://www.rdkit.org/) — Cheminformatics toolkit
- [PubChem](https://pubchem.ncbi.nlm.nih.gov/) — Chemical database