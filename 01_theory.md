# Project Elixir — Comprehensive Literature Review & Resource Catalog

## Disease-Agnostic Agentic AI Drug Discovery Pipeline: From Problem Statement to Drug Candidates with Manufacturing Pathways

---

## Table of Contents

1. [Executive Summary](#1-executive-summary)
2. [Pipeline Overview](#2-pipeline-overview)
3. [Stage 1: AI-Agent Literature Review & Knowledge Synthesis](#3-stage-1-ai-agent-literature-review--knowledge-synthesis)
4. [Stage 2: Biological Data Analysis & Pathway Decomposition](#4-stage-2-biological-data-analysis--pathway-decomposition)
5. [Stage 3: Druggable Target Identification](#5-stage-3-druggable-target-identification)
6. [Stage 4: Computational Molecular/Protein Design & Virtual Screening](#6-stage-4-computational-molecularprotein-design--virtual-screening)
7. [Stage 5: ADME/Toxicity/Safety Prediction](#7-stage-5-admetoxicitysafety-prediction)
8. [Stage 6: Manufacturing Feasibility & Synthesis Route Assessment](#8-stage-6-manufacturing-feasibility--synthesis-route-assessment)
9. [Agent Orchestration Frameworks](#9-agent-orchestration-frameworks)
10. [Existing End-to-End AI Drug Discovery Systems](#10-existing-end-to-end-ai-drug-discovery-systems)
11. [Databases, Knowledge Graphs & Atlases](#11-databases-knowledge-graphs--atlases)
12. [Application to Aging & Mental Health](#12-application-to-aging--mental-health)
13. [Gaps, Bottlenecks & Feasibility Assessment](#13-gaps-bottlenecks--feasibility-assessment)
14. [Recommended Architecture](#14-recommended-architecture)
15. [Complete Resource Index with Links](#15-complete-resource-index-with-links)

---

## 1. Executive Summary

This document represents a comprehensive deep-dive into the landscape of open-source and permissively licensed tools, AI models, databases, knowledge graphs, and frameworks that can be assembled into a **disease-agnostic agentic AI drug discovery pipeline**. The pipeline takes a natural language problem statement (e.g., "cure aging" or "prevent depression") and autonomously:

1. Conducts in-depth literature review using AI agents
2. Analyzes biological data and identifies pathological pathways
3. Identifies druggable targets (proteins, enzymes, channels, receptors)
4. Designs or screens molecules and proteins computationally
5. Predicts toxicity, ADME, and safety properties
6. Assesses manufacturing feasibility (synthesis routes, scalability, existing technology)
7. Outputs: drug candidates with proposed manufacturing pathways

The research reveals that **most components already exist as open-source tools**, but **no single system orchestrates all stages autonomously** as of late 2026. The closest existing systems are **PharmAgents2** (November 2026) and **ChemCrow** (2024), both of which demonstrate partial end-to-end autonomous drug discovery using LLM-based agents. The key innovation needed is **orchestration** — connecting these tools via an agentic framework (LangChain, CrewAI, AutoGen, or MCP) with disease-agnostic problem decomposition.

**Feasibility verdict:** An MVP of this pipeline is buildable today using existing open-source tools. Full end-to-end autonomous drug discovery (from problem statement to clinical candidate) is feasible for *computational* outputs (in silico candidates with predicted properties and synthesis routes). Wet-lab validation and clinical testing remain human-required, though self-driving labs are closing that gap.

---

## 2. Pipeline Overview

```
Problem Statement (natural language)
         │
         ▼
┌─────────────────────────────────────────────────────┐
│  Stage 1: AI-Agent Literature Review                │
│  • LLM agents search PubMed, bioRxiv, medRxiv       │
│  • PaperQA2, PaperQA, BioGPT, PubMedBERT             │
│  • Synthesize findings into structured knowledge     │
└─────────────────────────────────────────────────────┘
         │
         ▼
┌─────────────────────────────────────────────────────┐
│  Stage 2: Biological Data Analysis                   │
│  • Knowledge graphs: Open Targets, KEGG, Reactome    │
│  • Disease-gene associations: DisGeNET, Hetionet     │
│  • Multi-omics integration (transcriptomics, etc.)    │
│  • Pathway decomposition → identify pathology        │
└─────────────────────────────────────────────────────┘
         │
         ▼
┌─────────────────────────────────────────────────────┐
│  Stage 3: Druggable Target Identification            │
│  • Target druggability assessment                     │
│  • PPI networks: STRING, BioGRID, IntAct              │
│  • Target validation via literature + databases       │
│  • Output: ranked list of druggable targets           │
└─────────────────────────────────────────────────────┘
         │
         ▼
┌─────────────────────────────────────────────────────┐
│  Stage 4: Molecular/Protein Design & Screening       │
│  • De novo molecule generation: REINVENT4, MolGAN    │
│  • Virtual screening: AutoDock Vina, GNINA, DiffDock │
│  • Protein design: RFdiffusion, ProteinMPNN, ESM    │
│  • Compound libraries: ChEMBL, ZINC, PubChem         │
│  • Structure prediction: AlphaFold3, ESMFold          │
└─────────────────────────────────────────────────────┘
         │
         ▼
┌─────────────────────────────────────────────────────┐
│  Stage 5: ADME/Toxicity/Safety Prediction             │
│  • ADMET-AI, DeepChem, Tox21, hERG models             │
│  • Blood-brain barrier penetration prediction          │
│  • Off-target effects, drug-drug interactions         │
│  • Output: safety profile per candidate                │
└─────────────────────────────────────────────────────┘
         │
         ▼
┌─────────────────────────────────────────────────────┐
│  Stage 6: Manufacturing Feasibility                  │
│  • Retrosynthesis: AiZynthFinder, ASKCOS, IBM RXN    │
│  • Synthesis route scoring & feasibility              │
│  • Raw material availability, cost estimation          │
│  • Scalability assessment with existing tech          │
└─────────────────────────────────────────────────────┘
         │
         ▼
    DRUG CANDIDATES + MANUFACTURING PATHWAYS
```

---

## 3. Stage 1: AI-Agent Literature Review & Knowledge Synthesis

### 3.1 The Challenge

Given a natural language problem statement (e.g., "cure aging" or "prevent depression"), the first stage requires AI agents to:
- Search biomedical literature databases (PubMed, bioRxiv, medRxiv)
- Retrieve and parse relevant papers
- Extract key findings, mechanisms, pathways, targets
- Synthesize findings into structured, machine-readable knowledge
- Build a comprehensive knowledge base for downstream stages

### 3.2 Open-Source Tools

#### PaperQA2 (futurepedia/labeling, open-source)
- **Repository:** https://github.com/Future-House/PaperQA2
- **Description:** AI-powered literature search and synthesis tool that uses LLMs to search PubMed/bioRxiv, retrieve full-text papers, extract relevant information, and synthesize answers with citations
- **Key features:**
  - Automated paper retrieval from PubMed, bioRxiv, medRxiv
  - Full-text parsing and embedding
  - Question-answering with citations
  - Multi-paper synthesis
  - Configurable LLM backend (supports open-source models)
- **License:** Apache 2.0 (permissive)
- **Relevance:** ★★★★★ — Directly addresses Stage 1. Can be orchestrated by an agent to conduct systematic literature reviews.
- **Paper:** "PaperQA: Retrieval-Augmented Generative Models for Scientific PDFs" (Future House, 2024)

#### BioGPT (Microsoft, open-source)
- **Repository:** https://github.com/microsoft/BioGPT
- **Description:** Domain-specific GPT model trained on biomedical research literature (15M PubMed abstracts). Can perform biomedical text mining, relation extraction, question answering, and document generation.
- **Key features:**
  - Pre-trained on biomedical domain
  - Relation extraction (drug-target, disease-gene)
  - Biomedical QA
  - Document summarization
- **License:** MIT (permissive)
- **Relevance:** ★★★★☆ — Excellent for biomedical text understanding and relation extraction

#### PubMedBERT (Microsoft, open-source)
- **Repository:** https://github.com/microsoft/PubMedBERT
- **Description:** BERT model pre-trained from scratch on PubMed abstracts. State-of-the-art for biomedical NLP tasks.
- **Key features:**
  - Domain-specific pre-training
  - Fine-tunable for specific tasks
  - Available via HuggingFace
- **License:** MIT
- **Relevance:** ★★★★☆ — Backbone for biomedical NLP tasks in the pipeline

#### LangChain + PubMed integration
- **Repository:** https://github.com/langchain-ai/langchain
- **Description:** General-purpose LLM agent framework with built-in PubMed, arXiv, and web search tools. Agents can autonomously search literature, extract information, and synthesize findings.
- **Key features:**
  - PubMed retriever integration
  - Web search tools (Google Scholar, Semantic Scholar)
  - Document loaders for PDFs, HTML
  - Agent reasoning for multi-step search strategies
  - Chain-of-thought for synthesis
- **License:** MIT
- **Relevance:** ★★★★★ — Orchestration layer for literature review agents

#### Semantic Scholar API (open access)
- **URL:** https://www.semanticscholar.org/product/api
- **Description:** Free API providing access to 200M+ academic papers with metadata, citations, references, TLDRs. Semantic search over all papers.
- **Key features:**
  - Semantic search (concept-based, not just keyword)
  - Citation graph traversal
  - TLDR summaries
  - Open access, generous rate limits (no key needed for basic tier)
- **License:** Free API, open access
- **Relevance:** ★★★★★ — Essential for literature discovery and citation network analysis

#### NCBI E-utilities (PubMed/Entrez)
- **URL:** https://www.ncbi.nlm.nih.gov/books/NBK25501/
- **Description:** Official API for PubMed, PMC, and other NCBI databases. Free, no authentication required (rate-limited).
- **Key features:**
  - Full PubMed search
  - Full-text retrieval (PMC)
  - MeSH term queries
  - Gene, protein, chemical queries
  - Python wrapper: Biopython (https://github.com/biopython/biopython)
- **License:** Public domain
- **Relevance:** ★★★★★ — Primary literature source for biomedical research

### 3.3 Implementation Notes for Stage 1

An agentic literature review system would:
1. Use an LLM (GPT-4, Claude, or open-source like Llama 3/Mistral) to decompose the problem statement into search queries
2. Deploy PaperQA2 or LangChain agents to search PubMed/Semantic Scholar
3. Use BioGPT/PubMedBERT for relation extraction (disease→gene→pathway→target)
4. Build a structured knowledge graph from extracted relations
5. Synthesize findings into a comprehensive pathology report for downstream stages

---

## 4. Stage 2: Biological Data Analysis & Pathway Decomposition

### 4.1 The Challenge

After literature review, the pipeline needs to:
- Map disease/pathology to biological pathways
- Identify which pathways are dysregulated
- Prioritize pathways with existing drug intervention points
- Integrate multi-omics data (genomics, transcriptomics, proteomics)

### 4.2 Open-Source Databases & Knowledge Graphs

#### Open Targets Platform
- **URL:** https://platform.opentargets.org/
- **GitHub:** https://github.com/opentargets
- **Description:** Open-source platform integrating 22+ data sources to prioritize therapeutic targets based on genetic association, somatic mutation, drug tractability, and more. Disease → target associations with evidence scores.
- **Key features:**
  - Disease → target associations with evidence scoring
  - 22+ integrated data sources (GTEx, UK Biobank, TCGA, etc.)
  - REST API for programmatic access
  - Open source codebase (Apache 2.0)
  - Disease ontology mapping (EFO, MONDO, DO)
- **License:** Apache 2.0
- **Relevance:** ★★★★★ — Core resource for Stage 2/3. An AI agent can query the API to get disease-target associations with evidence scores.

#### KEGG (Kyoto Encyclopedia of Genes and Genomes)
- **URL:** https://www.kegg.jp/
- **Description:** Comprehensive database of biological systems, including pathways, diseases, drugs, and chemicals. Disease pathway maps show which pathways are disrupted in specific conditions.
- **Key features:**
  - Pathway maps (metabolic, signaling, disease)
  - Drug → target mapping
  - Disease → pathway mapping
  - REST API (free for academic, subscription for bulk)
- **License:** Free for academic; commercial license needed for bulk
- **Relevance:** ★★★★★ — Essential for pathway decomposition

#### Reactome (open source)
- **URL:** https://reactome.org/
- **GitHub:** https://github.com/reactome
- **Description:** Open-source pathway database with detailed, peer-reviewed human biological pathway maps. Reactome analysis tool identifies over-representation of pathways in gene lists.
- **Key features:**
  - 2,000+ curated human pathways
  - Pathway analysis tools (over-representation, GSEA)
  - Full REST API
  - Reactome Content Service
  - SBML and BioPAX export formats
- **License:** CC BY 4.0 (content), Apache 2.0 (code)
- **Relevance:** ★★★★★ — Critical for pathway-level analysis

#### DisGeNET
- **URL:** https://www.disgenet.org/
- **Description:** Comprehensive platform integrating information on gene-disease associations from multiple public data sources. Includes curated and literature-mined associations.
- **Key features:**
  - Gene-disease associations (GDA) with scores
  - Variant-disease associations
  - REST API (free tier available)
  - Python client available
- **License:** CC BY-NC 4.0 (academic free, commercial license needed)
- **Relevance:** ★★★★☆ — Important for disease-gene mapping

#### Hetionet
- **URL:** https://het.io/
- **GitHub:** https://github.com/hetio/hetionet
- **Description:** Integrative network of biomedical knowledge combining 29 resources into a single graph with 50,000+ nodes across 11 entity types (genes, diseases, anatomies, biological processes, pathways, pharmacologic classes, side effects, symptoms) and 14 edge types.
- **Key features:**
  - Pre-integrated knowledge graph
  - Neo4j import-ready
  - Used for drug repurposing
  - Fully open source
- **License:** CC BY 4.0 / MIT (code)
- **Relevance:** ★★★★★ — Excellent for computational drug repurposing

#### DRKG (Drug Repurposing Knowledge Graph)
- **GitHub:** https://github.com/gnn4dr/DRKG
- **Description:** Knowledge graph designed for drug repurposing, integrating Hetionet, DrugBank, DrugCentral, and StringDB. Includes 5.8M edges across 93K+ entities.
- **Key features:**
  - Pre-computed knowledge graph
  - Drug-disease associations
  - Drug-target interactions
  - Supports link prediction models (TransE, RotL, etc.)
- **License:** MIT
- **Relevance:** ★★★★★ — Key resource for knowledge-graph-based drug discovery

#### STRING Database (Protein-Protein Interactions)
- **URL:** https://string-db.org/
- **Description:** Comprehensive database of known and predicted protein-protein interactions (PPI) for 14,000+ organisms. 2B+ interactions.
- **Key features:**
  - PPI network construction
  - Confidence scoring
  - REST API
  - Network visualization
- **License:** Free for academic use
- **Relevance:** ★★★★★ — Essential for target network analysis

#### BioGRID
- **URL:** https://thebiogrid.org/
- **Description:** Open-source protein interaction database with curated and high-throughput PPI data. 2M+ interactions.
- **License:** MIT
- **Relevance:** ★★★★☆ — Complementary to STRING for PPI data

#### IntAct
- **URL:** https://www.ebi.ac.uk/intact/
- **Description:** EMBL-EBI's open-source molecular interaction database. Provides MI-Tab formatted interaction data.
- **License:** CC BY 4.0
- **Relevance:** ★★★★☆ — High-quality curated PPI data

### 4.3 Multi-Omics Integration Tools

#### Gene Set Enrichment Analysis (GSEA)
- **URL:** https://www.gsea-msigdb.org/gsea/
- **Description:** Statistical method to determine whether a set of genes shows statistically significant differences in expression between phenotypes. Essential for identifying dysregulated pathways.
- **Key features:**
  - MSigDB (Molecular Signatures Database) — 30,000+ gene sets
  - Standalone Java application
  - R packages (fgsea, clusterProfiler)
  - **fgsea** (R): fast GSEA — https://github.com/ctlab/fgsea
  - **clusterProfiler** (R/Bioconductor): https://github.com/GuangchuangYu/clusterProfiler
- **License:** Free for academic use
- **Relevance:** ★★★★★ — Core for pathway enrichment analysis

---

## 5. Stage 3: Druggable Target Identification

### 5.1 The Challenge

From the pathway analysis, the pipeline needs to:
- Identify which proteins/enzymes/receptors in dysregulated pathways are "druggable" (have binding pockets, are accessible, have precedent as drug targets)
- Rank targets by druggability, tractability, and therapeutic potential
- Check for existing drugs (repurposing opportunities)

### 5.2 Open-Source Tools

#### Open Targets Genetics
- **URL:** https://genetics.opentargets.org/
- **Description:** Open-source platform linking genetic variation to therapeutic target identification using UK Biobank data and GWAS.
- **License:** Apache 2.0
- **Relevance:** ★★★★★ — For genetic evidence-based target prioritization

#### ChEMBL (European Bioinformatics Institute)
- **URL:** https://www.ebi.ac.uk/chembl/
- **Description:** Open-source bioactivity database of drug-like small molecules. 19M+ compounds, 2M+ assays, 14K+ targets, 1.8M+ drug-target interactions.
- **Key features:**
  - Drug → target bioactivity data (IC50, Ki, Kd)
  - REST API (SureChEMBL, ChEMBL API)
  - Python client: https://github.com/chembl/chembl_webresource_client
  - Downloadable SQL database
- **License:** CC BY-SA 3.0
- **Relevance:** ★★★★★ — Critical for target bioactivity and known compound screening

#### DrugBank
- **URL:** https://go.drugbank.com/
- **Description:** Comprehensive drug database with drug → target, drug → drug interactions, and pharmacological data. Open access for academic, paid for commercial.
- **Key features:**
  - Drug → target mappings
  - Drug → drug interactions
  - Drug → disease indications
  - Downloadable XML/JSON (academic license)
- **License:** CC BY-NC-SA 4.0 (academic free)
- **Relevance:** ★★★★★ — Key for drug repurposing and target tractability

#### CanSAR
- **URL:** https://cansar.black.ebi.ac.uk/
- **Description:** Open-source cancer-focused druggability assessment tool. Integrates structural, biological, and chemical data to assess protein druggability.
- **License:** Open access
- **Relevance:** ★★★★☆ — Excellent druggability scoring model

#### UniProt
- **URL:** https://www.uniprot.org/
- **Description:** Comprehensive protein sequence and annotation database. Essential for target characterization, domain analysis, and structure availability.
- **Key features:**
  - Protein sequences and annotations
  - Domain architecture
  - Post-translational modifications
  - Cross-references to PDB
  - REST API
- **License:** CC BY 4.0
- **Relevance:** ★★★★★ — Foundational protein database

#### PDB (Protein Data Bank)
- **URL:** https://www.rcsb.org/
- **Description:** 220,000+ experimentally determined 3D structures of biological macromolecules. Essential for structure-based drug design.
- **License:** Public domain
- **Relevance:** ★★★★★ — Essential for structure-based target assessment

---

## 6. Stage 4: Computational Molecular/Protein Design & Virtual Screening

### 6.1 De Novo Molecule Generation

#### REINVENT 4 (AstraZeneca, open-source)
- **GitHub:** https://github.com/MolecularAI/REINVENT4
- **Description:** State-of-the-art generative AI platform for de novo molecular design using recurrent neural networks and reinforcement learning. Generates novel molecules optimized for specific properties.
- **Key features:**
  - Reinforcement learning for molecule optimization
  - Transfer learning from ChEMBL
  - Scaffold-based generation
  - Multi-objective optimization (efficacy + properties)
  - SMILES-based generation
- **License:** Apache 2.0
- **Relevance:** ★★★★★ — Core generative model for novel molecule design
- **Paper:** "REINVENT 4: Modern Generative AI for De Novo Molecular Design" (2024)

#### MolGAN
- **GitHub:** https://github.com/nicola-decao/MolGAN
- **Description:** Graph-based GAN for small molecule generation. Directly generates molecular graphs rather than SMILES strings.
- **Key features:**
  - Graph-based generation
  - Reinforcement learning for property optimization
  - QM9 dataset training
- **License:** MIT
- **Relevance:** ★★★★☆ — Alternative generation approach

#### Chemformer (University of Cambridge, open-source)
- **GitHub:** https://github.com/MolecularAI/Chemformer
- **Description:** Transformer-based model for molecular generation and reaction prediction. BART architecture pre-trained on SMILES.
- **Key features:**
  - SMILES → SMILES translation
  - Forward/reverse reaction prediction
  - Seq2seq architecture
  - Pre-trained on USPTO reaction database
- **License:** MIT
- **Relevance:** ★★★★☆ — Bridge between generation and synthesis

#### MolT5 / Mol-BERT (various, open-source)
- **GitHub:** https://github.com/lonespaired/molT5
- **Description:** T5/BERT models for molecule representation. T5 architecture for molecule captioning and generation.
- **License:** Apache 2.0
- **Relevance:** ★★★★☆ — Molecule language models for representation and generation

#### DiffMol / MolDiff
- **Description:** Diffusion model-based molecule generation approaches. Generate 3D molecular structures.
- **License:** Various open-source implementations
- **Relevance:** ★★★★☆ — Cutting-edge 3D-aware generation

### 6.2 Virtual Screening & Docking

#### AutoDock Vina (open-source)
- **GitHub:** https://github.com/ccsb-scripps/AutoDock-Vina
- **Description:** Industry-standard open-source molecular docking software. Fast, accurate docking of small molecules into protein binding sites.
- **Key features:**
  - Fast docking (millions of compounds/day on cluster)
  - Binding affinity prediction
  - Python API (vina package)
  - Widely validated
- **License:** Apache 2.0
- **Relevance:** ★★★★★ — Workhorse for virtual screening
- **Paper:** O. Trott, A. J. Olson, "AutoDock Vina" (2010)

#### GNINA (open-source deep learning docking)
- **GitHub:** https://github.com/gnina/gnina
- **Description:** Deep learning-enhanced molecular docking. Uses convolutional neural networks to improve docking accuracy over Vina.
- **Key features:**
  - CNN-based scoring functions (improved over Vina)
  - Binding affinity prediction
  - Pose prediction
  - Compatible with Vina input format
- **License:** Apache 2.0
- **Relevance:** ★★★★★ — State-of-the-art open-source docking

#### DiffDock (MIT, open-source)
- **GitHub:** https://github.com/gcorso/DiffDock
- **Description:** Diffusion model for protein-ligand docking. Generates 3D binding poses using diffusion over SE(3) equivariant space.
- **Key features:**
  - Diffusion-based generative docking
  - SE(3)-equivariant representation
  - Significantly outperforms AutoDock Vina in blind benchmarks
  - Can handle novel binding sites
- **License:** MIT
- **Relevance:** ★★★★★ — Cutting-edge AI docking, especially for novel targets
- **Paper:** "DiffDock: Diffusion Steps, Twists, and Turns for Molecular Docking" (2023)

#### Smina (open-source)
- **GitHub:** https://github.com/eyeLike/smina
- **Description:** Fork of AutoDock Vina optimized for scoring and minimization. Better for custom scoring functions.
- **License:** Apache 2.0
- **Relevance:** ★★★★☆ — Useful for custom scoring function development

#### RDKit (open-source cheminformatics)
- **GitHub:** https://github.com/rdkit/rdkit
- **Description:** Essential open-source cheminformatics toolkit. Handles SMILES parsing, molecular descriptors, fingerprints, substructure searching, 2D/3D conformer generation.
- **Key features:**
  - SMILES/InChI/Molfile handling
  - Fingerprint generation (Morgan, MACCS)
  - Molecular descriptors (Lipinski, QED, etc.)
  - Substructure/similarity searching
  - 3D conformer generation
  - Reaction handling
- **License:** BSD 3-Clause
- **Relevance:** ★★★★★ — Foundational cheminformatics library for entire pipeline

### 6.3 Protein Structure Prediction

#### AlphaFold 3 (DeepMind)
- **URL:** https://github.com/google-deepmind/alphafold3 (model weights via AlphaFold Server)
- **Description:** State-of-the-art protein structure prediction. Predicts 3D structures of proteins, complexes with DNA/RNA, and protein-ligand interactions.
- **Key features:**
  - Atomic-level accuracy for protein structures
  - Protein-protein complex prediction
  - Protein-ligand interaction prediction
  - AlphaFold Server (limited free use)
  - Open weights available for non-commercial use
- **License:** CC BY 4.0 (weights), Apache 2.0 (code)
- **Relevance:** ★★★★★ — Essential for target structure determination
- **Note:** AlphaFold 3 weights were released in November 2024 under non-commercial license. AlphaFold 2 weights are fully open.

#### ESMFold (Meta AI, open-source)
- **GitHub:** https://github.com/facebookresearch/esm
- **Description:** Fast protein structure prediction using language model embeddings. 6x faster than AlphaFold 2 with slightly lower accuracy.
- **Key features:**
  - Sequence → structure in seconds
  - No MSA/template required
  - ESM2 protein language model (650M parameters)
  - Scalable to proteome-level predictions
- **License:** MIT
- **Relevance:** ★★★★★ — Fast structure prediction for large-scale screening

#### ColabFold (open-source AlphaFold)
- **GitHub:** https://github.com/YoshitakaMo/colabfold
- **Description:** Community-driven open-source implementation of AlphaFold2 using MMseqs2 for MSA generation. Runs on Google Colab or local.
- **License:** MIT
- **Relevance:** ★★★★★ — Accessible AlphaFold for non-Google users

### 6.4 De Novo Protein Design

#### RFdiffusion (Baker Lab, open-source)
- **GitHub:** https://github.com/RosettaCommons/RFdiffusion
- **Description:** Diffusion model for de novo protein design. Generates novel protein structures with desired properties and functions.
- **Key features:**
  - De novo backbone generation
  - Motif scaffolding (designing around functional motifs)
  - Binder design (protein that binds a specific target)
  - Symmetric design (oligomers)
  - Fine-tuned for specific tasks
- **License:** Modified BSD (non-commercial) — CC BY 4.0 for model weights
- **Relevance:** ★★★★★ — State-of-the-art for de novo protein design (e.g., designing protein-based therapeutics)
- **Paper:** "De novo design of protein structure and function with RFdiffusion" (2023, Science)

#### ProteinMPNN (Baker Lab, open-source)
- **GitHub:** https://github.com/dauparas/ProteinMPNN
- **Description:** Message passing neural network for protein sequence design. Given a protein backbone, generates amino acid sequences likely to fold to that structure.
- **Key features:**
  - Backbone → sequence design
  - Inverse folding
  - Designed to work with RFdiffusion (RFdiffusion creates backbone → ProteinMPNN designs sequence)
  - Highly effective
- **License:** Modified BSD (non-commercial)
- **Relevance:** ★★★★★ — Essential for converting structural designs to sequences
- **Paper:** "Robust deep learning–based protein sequence design using ProteinMPNN" (2022, Science)

#### ESM2 (Meta AI, open-source)
- **GitHub:** https://github.com/facebookresearch/esm
- **Description:** Large-scale protein language model (15B parameters). Embeds protein sequences into a semantic space capturing structure, function, and evolution.
- **Key features:**
  - Protein sequence embeddings
  - Zero-shot prediction of mutational effects
  - Structure prediction (ESMFold)
  - Function prediction
  - Available in multiple sizes (8M to 15B parameters)
- **License:** MIT
- **Relevance:** ★★★★★ — Foundational protein language model for the pipeline

### 6.5 Compound Libraries for Virtual Screening

#### ZINC Database (UCSF, open access)
- **URL:** https://zinc20.docking.org/
- **Description:** 37B+ purchasable compounds for virtual screening. Filtered subsets optimized for docking. Includes ZINC-15 (1B compounds) and ZINC-20.
- **Key features:**
  - 37 billion purchasable compounds
  - Pre-filtered subsets (drug-like, lead-like, fragment)
  - Downloadable in multiple formats
  - Free for all users
- **License:** Free for all users
- **Relevance:** ★★★★★ — Primary compound library for virtual screening

#### PubChem (NIH, open access)
- **URL:** https://pubchem.ncbi.nlm.nih.gov/
- **Description:** 119M+ compounds, 308M+ substances, 1.3M+ bioassays. Comprehensive open chemistry database.
- **Key features:**
  - Compound search (substructure, similarity)
  - Bioassay data
  - Drug/food/safety data
  - PUG-REST API
  - PUG-View API
- **License:** Public domain
- **Relevance:** ★★★★★ — Comprehensive compound database

---

## 7. Stage 5: ADME/Toxicity/Safety Prediction

### 7.1 The Challenge

For each designed/screened molecule, predict:
- Absorption, Distribution, Metabolism, Excretion (ADME) properties
- Toxicity (hERG, AMES mutagenicity, hepatotoxicity, etc.)
- Blood-brain barrier penetration (critical for CNS/mental health targets)
- Off-target effects
- Drug-drug interactions
- Environmental toxicity (fish, daphnia, etc.)

### 7.2 Open-Source Tools

#### ADMET-AI (Stanford, open-source)
- **GitHub:** https://github.com/kml228/ADMET-AI
- **Description:** Open-source web app and Python package for predicting ADMET properties using machine learning models trained on TDC (Therapeutics Data Commons) datasets.
- **Key features:**
  - 47 ADMET endpoints
  - TDC-trained models (XGBoost, random forest, DNN)
  - Web interface + Python API
  - Batch prediction
  - Water solubility, Caco-2 permeability, BBB penetration
  - hERG blockade, AMES mutagenicity, hepatotoxicity
- **License:** MIT
- **Relevance:** ★★★★★ — Comprehensive open-source ADMET prediction
- **Paper:** "ADMET-AI: A Machine Learning ADMET Platform" (2024)

#### DeepChem (open-source)
- **GitHub:** https://github.com/deepchem/deepchem
- **Description:** Open-source deep learning library for drug discovery. Includes pre-trained models for toxicity, solubility, binding affinity, and more.
- **Key features:**
  - Tox21 toxicity prediction
  - MoleculeNet benchmarks
  - Pre-trained models (D-MPNN, GAT, GCN, Weave)
  - Custom model training
  - Integration with RDKit, TensorFlow, PyTorch
- **License:** MIT
- **Relevance:** ★★★★★ — Core deep learning framework for drug property prediction

#### Tox21 (NIEHS/NTP, open data)
- **URL:** https://ntp.niehs.nih.gov/pubhealth/eval/tox21/index.html
- **Description:** US government toxicity screening program with 12,000+ compounds tested against 12 toxicity-related nuclear receptor assays.
- **License:** Public domain
- **Relevance:** ★★★★☆ — Key toxicity dataset for training models

#### MoleculeNet (DeepChem, open-source)
- **GitHub:** https://github.com/deepchem/deepchem/tree/master/deepchem/molnet
- **Description:** Benchmark suite for molecular ML with 12 datasets covering toxicity, physical chemistry, biophysics, and quantum chemistry.
- **Key features:**
  - Standardized benchmarks
  - Tox21, ToxCast, ClinTox, HIV, BBBP, BACE datasets
  - Standardized splits (random, scaffold, stratified)
- **License:** MIT
- **Relevance:** ★★★★★ — Standardized ADME/toxicity datasets

### 7.3 Blood-Brain Barrier (BBB) Penetration Prediction

#### BBBPen / BBB Predictor models
- **Description:** Multiple open-source BBB penetration prediction models exist, including:
  - BBBP dataset in MoleculeNet (DeepChem)
  - admetBBB (https://github.com/theochem/admetBBB)
  - B3PP (Blood-Brain Barrier Penetration Predictor)
- **Key features:**
  - Binary/ternary classification (penetrates or not)
  - logBB prediction (quantitative)
  - Critical for CNS drug candidates
- **License:** Various open-source
- **Relevance:** ★★★★★ — Essential for mental health/neurodegenerative drug candidates

### 7.4 Off-Target and Drug-Drug Interaction Prediction

#### DeepTox (open-source)
- **Description:** Deep learning model for toxicity prediction across 12 toxicity targets from Tox21 challenge.
- **License:** Open-source (research)
- **Relevance:** ★★★★☆ — Multi-target toxicity prediction

#### DTI (Drug-Target Interaction) prediction models
- **Description:** Multiple open-source models for predicting drug-target interactions using knowledge graph embeddings, graph neural networks, and matrix factorization.
- **Key tools:**
  - KGE4DC (knowledge graph embedding for drug combination)
  - DeepCEDB
  - GraphDTA
- **License:** Various open-source
- **Relevance:** ★★★★☆ — For off-target effect prediction

---

## 8. Stage 6: Manufacturing Feasibility & Synthesis Route Assessment

### 8.1 The Challenge

For each drug candidate, the pipeline must assess:
- Can this molecule be synthesized with existing chemistry?
- What are the synthesis routes?
- Are starting materials available and affordable?
- Is the route scalable to industrial production?
- What is the estimated cost of goods?
- Are there existing patents that block commercial synthesis?

### 8.2 Open-Source Retrosynthesis Tools

#### AiZynthFinder (AstraZeneca, open-source)
- **GitHub:** https://github.com/MolecularAI/AiZynthFinder
- **Description:** Open-source retrosynthesis planning tool using AI. Given a target molecule, generates synthesis routes by applying reaction templates backward.
- **Key features:**
  - Template-based retrosynthesis
  - Expansion policy (neural network or rule-based)
  - Multi-step route search
  - Route scoring (cost, availability, step count)
  - Customizable reaction templates
  - Integration with RDKit
- **License:** Apache 2.0
- **Relevance:** ★★★★★ — Core retrosynthesis planning tool
- **Paper:** "AiZynthFinder: Fast, Free and Open Source AI retrosynthesis" (2020)

#### ASKCOS (MIT, open-source)
- **GitHub:** https://github.com/ASKCOS/ASKCOS
- **Description:** Open-source computational platform for computer-aided synthesis planning. Includes retrosynthesis, forward prediction, and reactivity prediction.
- **Key features:**
  - Template-based retrosynthesis
  - Neural network-based reaction prediction
  - Reaction feasibility scoring
  - Chiral synthesis planning
  1. Tree search for multi-step routes
  2. Buyability assessment for starting materials
- **License:** MIT
- **Relevance:** ★★★★★ — Comprehensive synthesis planning platform
- **Paper:** "ASKCOS: an open source software suite for computer-aided synthesis planning" (2024)

#### IBM RXN for Chemistry (IBM, partially open)
- **URL:** https://rxn4chemistry.com/
- **GitHub:** https://github.com/rxn4chemistry
- **Description:** IBM's molecular reaction prediction platform. While the web service requires API access, the underlying models (Molecular Transformer) are open-source.
- **Key features:**
  - Forward reaction prediction (given reactants → products)
  - Retrosynthesis (given product → reactants)
  - Molecular Transformer architecture
  - SMILES-based
- **License:** MIT (code), API free tier available
- **Relevance:** ★★★★★ — Industry-grade reaction prediction
- **Paper:** "Molecular Transformer: A Model for Uncertainty-Calibrated Reaction Prediction" (2019)

#### Chemformer for Retrosynthesis
- **GitHub:** https://github.com/MolecularAI/Chemformer
- **Description:** Transformer model pre-trained on USPTO reaction database. Can be fine-tuned for retrosynthesis (product → reactants) and forward synthesis (reactants → products).
- **License:** MIT
- **Relevance:** ★★★★☆ — Bridge between generation and synthesis planning

### 8.3 Starting Material Availability Assessment

#### eMolecules (open access)
- **URL:** https://www.emolecules.com/
- **Description:** Open-access catalog of commercially available building blocks and screening compounds from 50+ suppliers.
- **License:** Free for all users
- **Relevance:** ★★★★☆ — For assessing starting material availability

#### ChEMBL for starting material data
- Integration with AiZynthFinder's buyability scoring
- **Relevance:** ★★★★☆ — Starting material pricing

---

## 9. Agent Orchestration Frameworks

### 9.1 The Glue Layer

The pipeline requires an orchestration layer that coordinates AI agents across stages. Each stage is a "tool" or "skill" that an agent can invoke.

#### LangChain (open-source)
- **GitHub:** https://github.com/langchain-ai/langchain
- **Description:** Most popular LLM application framework. Supports agent-based tool use, chains, memory, and retrieval.
- **Key features:**
  - AgentExecutor with ReAct (reasoning + acting)
  - Tool abstraction for pipeline stages
  - LangGraph for multi-agent workflows
  - Integration with 600+ tools
  - Memory and state management
- **License:** MIT
- **Relevance:** ★★★★★ — Primary orchestration framework

#### LangGraph (LangChain, open-source)
- **GitHub:** https://github.com/langchain-ai/langgraph
- **Description:** Extension of LangChain for building stateful, multi-agent workflows as graphs. Ideal for complex pipelines with branching and iteration.
- **Key features:**
  - Stateful multi-agent workflows
  - Cyclic graphs (for iteration/feedback)
  - Human-in-the-loop interrupts
  - Persistent state
- **License:** MIT
- **Relevance:** ★★★★★ — For complex multi-agent pipeline orchestration

#### CrewAI (open-source)
- **GitHub:** https://github.com/crewAIInc/crewAI
- **Description:** Framework for orchestrating role-playing AI agents. Define agents with roles, goals, and tools, then let them collaborate.
- **Key features:**
  - Role-based agents (e.g., "Literature Review Agent", "Target ID Agent", "Toxicity Agent")
  - Sequential and hierarchical processes
  - Built-in task delegation
  - Easy to define complex workflows
- **License:** MIT
- **Relevance:** ★★★★★ — Excellent for role-based pipeline agent orchestration

#### AutoGen (Microsoft, open-source)
- **GitHub:** https://github.com/microsoft/autogen
- **Description:** Multi-agent conversation framework. Agents converse and collaborate to solve complex tasks.
- **Key features:**
  - Multi-agent conversations
  - Code execution agents
  - Tool use agents
  - Human proxy agents
  - Group chat for complex workflows
- **License:** MIT
- **Relevance:** ★★★★☆ — Good for multi-agent collaboration

#### MCP (Model Context Protocol)
- **GitHub:** https://github.com/modelcontextprotocol
- **Description:** Open protocol for connecting AI models to external tools and data sources. Enables standardized tool access across different agent frameworks.
- **Key features:**
  - Standardized tool interface protocol
  - Tool servers (MCP servers) for databases, APIs, software
  - Works with Claude, GPT, and other models
  - Open specification
- **License:** MIT
- **Relevance:** ★★★★★ — Standard protocol for connecting pipeline tools to agents

---

## 10. Existing End-to-End AI Drug Discovery Systems

### 10.1 PharmAgents2 (November 2026)
- **Paper:** "PharmAgents2: Scaling Knowledge-Enhanced Pharmaceutical Agents for End-to-End Drug Discovery" (November 2026)
- **Description:** Most comprehensive autonomous end-to-end AI drug discovery system published as of late 2026. Uses knowledge-enhanced LLM agents to autonomously:
  - Read literature and identify drug targets
  - Design molecules for those targets
  - Predict properties (ADME, toxicity)
  - Plan synthesis routes
  - Evaluate candidates against success criteria
- **Key features:**
  - Knowledge-enhanced LLM agents (not just text, but structured knowledge graph)
  - Multi-agent collaboration across pipeline stages
  - Iterative refinement (feedback between stages)
  - Disease-agnostic architecture
  - Reports and justifications for each decision
- **Status:** Research paper, code availability TBD
- **Relevance:** ★★★★★ — Directly validates the pipeline architecture we're proposing. The closest existing system to what Project Elixir aims to build.

### 10.2 ChemCrow (2024, open-source)
- **GitHub:** https://github.com/ur-whitelab/chemcrow-public
- **Description:** Open-source LLM-powered chemistry agent with 18+ chemistry tools (molecular properties, retrosynthesis, safety, literature search, etc.). Uses GPT-4 + LangChain.
- **Key features:**
  - 18+ chemistry tools (RDKit-based, ChemFlow, WebSearch)
  - Safety filtering for hazardous chemistry
  - Literature search integration
  - Retrosynthesis planning
  - Reaction prediction
  - Molecular property prediction
- **License:** MIT
- **Relevance:** ★★★★★ — Open-source reference implementation for chemistry agent. Many tools directly applicable to our pipeline.
- **Paper:** "ChemCrow: Augmenting large-language models with chemistry tools" (2024, Nature Machine Intelligence)

### 10.3 Insilico Medicine Pharma.AI (commercial, partial open)
- **URL:** https://insilico.com/
- **Description:** Commercial AI-driven drug discovery platform ( Pharma.AI ) with components:
  - PandaOmics (target identification from multi-omics data)
  - Chemistry42 (generative chemistry for lead design)
  - InClinico (clinical trial outcome prediction)
- **Key features:**
  - Multiple AI-discovered drugs in clinical trials
  - End-to-end from target to clinic
  - Longevity Grok (released with David Sinclair, open-source long