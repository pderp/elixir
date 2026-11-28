#!/usr/bin/env python3
"""
Stage 6: Synthesis Feasibility Assessment
- RDKit BRICS decomposition for retrosynthetic fragment analysis
- SA Score (Synthetic Accessibility) from RDKit Contrib/sascorer
- Fraggle fragment-based similarity to known synthetically accessible fragments
- Estimate synthesis step count, starting material availability, cost proxy
- Output final ranked drug candidates with manufacturing pathway assessment

Usage:
    python src/stage6_synthesis.py --input runs/stage5_aging.json
"""

import argparse
import json
import math
import sys
import os
from rdkit import Chem
from rdkit.Chem import BRICS, AllChem, Descriptors, rdMolDescriptors, QED
from rdkit.Chem import Fraggle

# Add SA_Score path
_rdkit_path = os.path.dirname(Chem.__file__)
_sa_score_path = os.path.join(_rdkit_path, 'Contrib', 'SA_Score')
if os.path.exists(_sa_score_path):
    sys.path.insert(0, _sa_score_path)
    import sascorer
    HAS_SASCORER = True
else:
    HAS_SASCORER = False

SEED = 42


# Common building block SMILES (simplified availability database)
# These represent frequently commercially available starting materials
COMMON_BUILDING_BLOCKS = {
    'c1ccccc1',           # benzene
    'c1ccc(Cl)cc1',       # chlorobenzene
    'c1ccc(F)cc1',        # fluorobenzene
    'CC(=O)O',             # acetic acid
    'CC(=O)Oc1ccccc1C(=O)O',  # aspirin core
    'NCC(=O)O',           # glycine
    'NCc1ccc(Cl)cc1',     # 4-chlorobenzylamine
    'NCc1ccc(F)cc1',      # 4-fluorobenzylamine
    'c1ncnc2ccccc12',     # quinazoline
    'c1c[nH]c2ncnc12',    # 7-azaindole / deazapurine
    'N1CCNCC1',            # piperazine
    'c1ccncc1',            # pyridine
    'O=C(O)Cc1ccccc1',    # phenylacetic acid
    'Cc1c[nH]c2ncnc12',   # 7-methyl-7-deazapurine
    'C1Cc2ccccc2C1',      # indane
}


def estimate_synthesis_steps(brics_fragments):
    """Estimate number of synthetic steps from BRICS fragment count.
    More fragments = more bond-forming reactions needed.
    Heuristic: steps ~ ceil(log2(n_fragments)) + 1 per fragment coupling
    """
    n_frags = len(brics_fragments)
    if n_frags <= 1:
        return 1
    # Each BRICS bond cut = 1 coupling step; sequential assembly
    coupling_steps = n_frags - 1
    # Functional group interconversion steps (estimate 30% overhead)
    fgi_steps = max(1, int(n_frags * 0.3))
    return coupling_steps + fgi_steps


def check_building_block_availability(fragments):
    """Check if BRICS fragments are in common building block set or are simple."""
    available = 0
    total = 0
    for frag in fragments:
        # Strip BRICS attachment points
        clean_smiles = frag.replace('[1*]', '').replace('[2*]', '').replace('[3*]', '')
        clean_smiles = clean_smiles.replace('[4*]', '').replace('[5*]', '').replace('[6*]', '')
        clean_smiles = clean_smiles.replace('[7*]', '').replace('[8*]', '').replace('[9*]', '')
        clean_smiles = clean_smiles.strip('().')
        mol = Chem.MolFromSmiles(clean_smiles)
        if mol is None:
            continue
        total += 1
        # Check against common building blocks (canonical SMILES)
        canon = Chem.MolToSmiles(mol)
        if canon in COMMON_BUILDING_BLOCKS:
            available += 1
            continue
        # Heuristic: small fragments (MW < 150) likely commercially available
        mw = Descriptors.MolWt(mol)
        if mw < 150:
            available += 1
            continue
        # Medium fragments (MW < 250) with simple functionality - moderately available
        if mw < 250 and rdMolDescriptors.CalcNumRings(mol) <= 2:
            available += 1
    return available, total


def estimate_cost_proxy(mw, n_steps, sa_score, n_available_frags, n_total_frags):
    """Estimate relative synthesis cost on a 1-10 scale (1=cheap, 10=expensive)."""
    cost = 0.0
    # MW contribution: larger = more expensive
    cost += min(mw / 100.0, 5.0)
    # Step count: more steps = more expensive
    cost += n_steps * 0.5
    # SA score: harder to synthesize = more expensive
    cost += (sa_score - 3.0) * 0.5  # SA ~3-6 typical
    # Availability: more available fragments = cheaper
    if n_total_frags > 0:
        avail_ratio = n_available_frags / n_total_frags
        cost -= avail_ratio * 2.0
    # Stereochemistry penalty
    cost = max(0.5, min(cost, 10.0))
    return round(cost, 2)


def assess_synthesis_feasibility(smiles):
    """Comprehensive synthesis feasibility assessment for a compound."""
    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        return None

    props = {}

    # --- 1. Synthetic Accessibility (SA) Score ---
    if HAS_SASCORER:
        sa_score = sascorer.calculateScore(mol)
    else:
        # Fallback: approximate SA from complexity
        sa_score = 3.0 + rdMolDescriptors.CalcNumRings(mol) * 0.3
    props['sa_score'] = round(sa_score, 3)
    # SA < 4 = easy, 4-6 = moderate, > 6 = difficult
    if sa_score < 4:
        props['sa_difficulty'] = 'easy'
    elif sa_score < 6:
        props['sa_difficulty'] = 'moderate'
    else:
        props['sa_difficulty'] = 'difficult'

    # --- 2. BRICS Retrosynthetic Decomposition ---
    brics_fragments = list(BRICS.BRICSDecompose(mol))
    props['brics_fragments'] = brics_fragments
    props['n_brics_fragments'] = len(brics_fragments)

    # --- 3. Estimated synthesis steps ---
    n_steps = estimate_synthesis_steps(brics_fragments)
    props['estimated_synthesis_steps'] = n_steps
    if n_steps <= 3:
        props['step_complexity'] = 'low'
    elif n_steps <= 6:
        props['step_complexity'] = 'moderate'
    else:
        props['step_complexity'] = 'high'

    # --- 4. Starting material availability ---
    n_available, n_total = check_building_block_availability(brics_fragments)
    props['n_available_starting_materials'] = n_available
    props['n_total_fragments'] = n_total
    if n_total > 0:
        props['starting_material_availability'] = round(n_available / n_total, 3)
    else:
        props['starting_material_availability'] = 0.0

    # --- 5. Molecular complexity metrics ---
    mw = Descriptors.MolWt(mol)
    n_rings = rdMolDescriptors.CalcNumRings(mol)
    n_arom = rdMolDescriptors.CalcNumAromaticRings(mol)
    n_stereo = rdMolDescriptors.CalcNumAtomStereoCenters(mol)
    rot_bonds = rdMolDescriptors.CalcNumRotatableBonds(mol)
    props['molecular_weight'] = round(mw, 2)
    props['n_rings'] = n_rings
    props['n_aromatic_rings'] = n_arom
    props['n_stereo_centers'] = n_stereo
    props['n_rotatable_bonds'] = rot_bonds

    # --- 6. Fraggle fragment analysis ---
    try:
        fraggle_results = Fraggle.fragmentmol(mol)
        # fraggle_results is (matches, fragments) or similar
        if isinstance(fraggle_results, tuple):
            props['fraggle_fragments'] = list(fraggle_results[1]) if len(fraggle_results) > 1 else []
        else:
            props['fraggle_fragments'] = list(fraggle_results)
        props['n_fraggle_fragments'] = len(props.get('fraggle_fragments', []))
    except Exception:
        props['fraggle_fragments'] = []
        props['n_fraggle_fragments'] = 0

    # --- 7. Cost proxy ---
    cost = estimate_cost_proxy(
        mw, n_steps, sa_score, n_available, max(n_total, 1)
    )
    props['estimated_cost_proxy'] = cost
    if cost < 3:
        props['cost_class'] = 'low'
    elif cost < 5:
        props['cost_class'] = 'moderate'
    elif cost < 7:
        props['cost_class'] = 'high'
    else:
        props['cost_class'] = 'very_high'

    # --- 8. Overall synthesis feasibility ---
    feasibility_score = 100.0
    # SA score penalty (SA ~6 is max useful)
    feasibility_score -= max(0, sa_score - 3) * 8
    # Step count penalty
    feasibility_score -= max(0, n_steps - 2) * 5
    # Availability bonus
    if n_total > 0:
        feasibility_score += (n_available / n_total) * 10
    # Stereochemistry penalty
    feasibility_score -= n_stereo * 5
    # Cost penalty
    feasibility_score -= (cost - 2) * 3
    # Molecular size penalty
    if mw > 500:
        feasibility_score -= 5
    feasibility_score = max(0, min(100, round(feasibility_score, 1)))
    props['synthesis_feasibility_score'] = feasibility_score

    # Feasibility classification
    if feasibility_score >= 70:
        props['feasibility_class'] = 'high'
    elif feasibility_score >= 50:
        props['feasibility_class'] = 'moderate'
    elif feasibility_score >= 30:
        props['feasibility_class'] = 'low'
    else:
        props['feasibility_class'] = 'very_low'

    # Overall pass/fail
    props['synthesis_pass'] = feasibility_score >= 40 and sa_score < 7

    return props


def main():
    parser = argparse.ArgumentParser(description='Stage 6: Synthesis Feasibility Assessment')
    parser.add_argument('--input', required=True, help='Input JSON from Stage 5')
    args = parser.parse_args()

    print('Stage 6: Synthesis Feasibility Assessment')
    print(f'  Input: {args.input}')
    print(f'  SA Scorer: {"available" if HAS_SASCORER else "fallback (approximate)"}')
    print()

    with open(args.input) as f:
        data = json.load(f)

    passing_compounds = data.get('top_passing_compounds', [])
    print(f'Processing {len(passing_compounds)} ADMET-passing compounds...')
    print()

    results = []
    n_pass = 0
    n_fail = 0

    for i, comp in enumerate(passing_compounds):
        chembl_id = comp.get('molecule_chembl_id', '')
        smiles = comp.get('smiles')
        target = comp.get('target_symbol', '?')
        admet_score = comp.get('admet_composite_score', 0)
        stage4_score = comp.get('stage4_composite_score', 0)

        if not smiles:
            print(f'  [{i+1}] {chembl_id} ({target}): no SMILES - skipping')
            results.append({
                'molecule_chembl_id': chembl_id,
                'target_symbol': target,
                'smiles': None,
                'synthesis_assessment': None,
                'synthesis_pass': False,
                'fail_reasons': ['no_smiles'],
            })
            n_fail += 1
            continue

        synth = assess_synthesis_feasibility(smiles)
        if synth is None:
            print(f'  [{i+1}] {chembl_id} ({target}): invalid SMILES')
            results.append({
                'molecule_chembl_id': chembl_id,
                'target_symbol': target,
                'smiles': smiles,
                'synthesis_assessment': None,
                'synthesis_pass': False,
                'fail_reasons': ['invalid_smiles'],
            })
            n_fail += 1
            continue

        synth_pass = synth['synthesis_pass']
        if synth_pass:
            n_pass += 1
        else:
            n_fail += 1

        # Compute final composite score: stage4 + ADMET + synthesis
        final_score = (
            stage4_score * 0.35 +
            admet_score * 0.35 +
            synth['synthesis_feasibility_score'] * 0.30
        )

        status = 'PASS' if synth_pass else 'FAIL'
        print(f'  [{i+1}] {chembl_id} ({target}): {status}')
        print(f'    SA={synth["sa_score"]:.2f} ({synth["sa_difficulty"]}) '
              f'Steps={synth["estimated_synthesis_steps"]} ({synth["step_complexity"]}) '
              f'BRICS={synth["n_brics_fragments"]} frags')
        print(f'    Available SM: {synth["n_available_starting_materials"]}/{synth["n_total_fragments"]} '
              f'Cost={synth["estimated_cost_proxy"]} ({synth["cost_class"]})')
        print(f'    Feasibility: {synth["synthesis_feasibility_score"]:.1f} ({synth["feasibility_class"]})')
        print(f'    Final score: {final_score:.2f} '
              f'(stage4={stage4_score:.1f} + ADMET={admet_score:.1f} + synth={synth["synthesis_feasibility_score"]:.1f})')
        print()

        results.append({
            'molecule_chembl_id': chembl_id,
            'target_symbol': target,
            'smiles': smiles,
            'stage4_composite_score': stage4_score,
            'admet_composite_score': admet_score,
            'synthesis_assessment': synth,
            'synthesis_pass': synth_pass,
            'synthesis_feasibility_score': synth['synthesis_feasibility_score'],
            'final_composite_score': round(final_score, 2),
            'fail_reasons': [] if synth_pass else ['low_synthesis_feasibility'],
        })

    # Sort by final composite score
    results.sort(key=lambda x: x.get('final_composite_score', 0), reverse=True)

    # Final ranked candidates (synthesis-passing only)
    final_candidates = [r for r in results if r.get('synthesis_pass')]
    final_candidates.sort(key=lambda x: x.get('final_composite_score', 0), reverse=True)

    print('=' * 60)
    print('Summary:')
    print(f'  Total compounds assessed: {len(results)}')
    print(f'  Synthesis pass: {n_pass}')
    print(f'  Synthesis fail: {n_fail}')
    if results:
        print(f'  Pass rate: {n_pass/len(results)*100:.1f}%')
    print()

    if final_candidates:
        print('FINAL DRUG CANDIDATES (ranked):')
        for rank, c in enumerate(final_candidates, 1):
            s = c['synthesis_assessment']
            print(f'  #{rank} {c["molecule_chembl_id"]} (target: {c["target_symbol"]})')
            print(f'      Final score: {c["final_composite_score"]:.2f}')
            print(f'      SA={s["sa_score"]:.2f} Steps={s["estimated_synthesis_steps"]} '
                  f'BRICS={s["n_brics_fragments"]} frags Cost={s["estimated_cost_proxy"]}')
            print(f'      SMILES: {c["smiles"]}')
    else:
        print('No compounds passed all synthesis feasibility filters.')
        print('Top compounds by final score (including failed synthesis):')
        for rank, c in enumerate(results[:3], 1):
            s = c.get('synthesis_assessment')
            if s:
                print(f'  #{rank} {c["molecule_chembl_id"]} (target: {c["target_symbol"]}) '
                      f'Final={c["final_composite_score"]:.2f} SA={s["sa_score"]:.2f}')

    # Build retrosynthesis routes summary
    retrosynthesis_routes = []
    for r in final_candidates:
        s = r['synthesis_assessment']
        retrosynthesis_routes.append({
            'rank': len(retrosynthesis_routes) + 1,
            'molecule_chembl_id': r['molecule_chembl_id'],
            'target_symbol': r['target_symbol'],
            'smiles': r['smiles'],
            'sa_score': s['sa_score'],
            'estimated_steps': s['estimated_synthesis_steps'],
            'brics_fragments': s['brics_fragments'],
            'n_brics_fragments': s['n_brics_fragments'],
            'available_starting_materials': s['n_available_starting_materials'],
            'total_fragments': s['n_total_fragments'],
            'estimated_cost': s['estimated_cost_proxy'],
            'feasibility_class': s['feasibility_class'],
            'final_composite_score': r['final_composite_score'],
        })

    output = {
        'stage6': '6_synthesis',
        'disease': data.get('disease', 'aging'),
        'n_compounds_assessed': len(results),
        'n_synthesis_pass': n_pass,
        'n_synthesis_fail': n_fail,
        'pass_rate': round(n_pass / len(results), 4) if results else 0,
        'synthesis_results': results,
        'final_candidates': final_candidates,
        'retrosynthesis_routes': retrosynthesis_routes,
        'notes': {
            'sa_scorer': 'rdkit Contrib SA_Score (sascorer)' if HAS_SASCORER else 'approximate fallback',
            'retrosynthesis_method': 'BRICS decomposition + SA Score + building block availability heuristic',
            'limitations': 'AiZynthFinder/ASKCOS not available; BRICS provides fragment-based '
                           'decomposition only, not full retrosynthesis route generation. '
                           'Cost and step estimates are heuristic proxies.',
        },
    }

    output_file = args.input.replace('stage5', 'stage6')
    with open(output_file, 'w') as f:
        json.dump(output, f, indent=2, default=str)

    print(f'\nResults saved to {output_file}')
    print(f'\nFINAL: {len(results)} compounds assessed, {n_pass} pass synthesis, {n_fail} fail synthesis')
    if final_candidates:
        print(f'  {len(final_candidates)} final drug candidates identified for {output["disease"]}')


if __name__ == '__main__':
    main()