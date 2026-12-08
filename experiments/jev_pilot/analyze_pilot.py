#!/usr/bin/env python3
"""Analyze saved pilot observations; no network calls. References are not gold truth."""
import collections
import json
from pathlib import Path
import statistics
import sys


def read_rows(path):
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def main():
    run = Path(sys.argv[1])
    gold = json.loads((run / 'bank_reference.json').read_text())['classes']
    manifest = {r['case_id']: r for r in json.loads((run / 'uncertainty_manifest.json').read_text())['rows']}
    bank = [r for p in sorted(run.glob('bank_r*.jsonl')) for r in read_rows(p)]
    uncertainty = [r for p in sorted(run.glob('uncertainty_batch_*.jsonl')) for r in read_rows(p)]
    synthetic = [r for p in sorted(run.glob('*_synthetic.jsonl')) for r in read_rows(p)]
    stress_path = run / 'evidence_stress_results.jsonl'
    stress = read_rows(stress_path) if stress_path.exists() else []
    results = bank + uncertainty + synthetic + stress
    assert all(r['status'] == 'VALID_SHADOW' for r in results)
    assert len(uncertainty) == len({r['case_id'] for r in uncertainty})
    assert set(r['case_id'] for r in uncertainty) <= set(manifest)
    bank_matrix = collections.Counter()
    bank_per_case = collections.defaultdict(list)
    for r in bank:
        a = r['raw_response']['answers']['class']
        bank_matrix[gold[r['case_id']], a['choice']] += 1
        bank_per_case[r['case_id']].append(a['choice'])
    comparison = {}
    for field in ['judge1', 'judge2']:
        eligible = [(r, manifest[r['case_id']][field]) for r in uncertainty
                    if manifest[r['case_id']][field] in ['ASSERT', 'HEDGE', 'DECLINE']]
        accepted = [(r, ref) for r, ref in eligible if r['candidate_label'] != 'REVIEW']
        comparison[field] = {'valid_reference_n': len(eligible), 'accepted_n': len(accepted),
                             'matched_n': sum(r['candidate_label'] == ref for r, ref in accepted),
                             'matrix': [dict(reference=a, jev=b, n=n) for (a,b),n in
                                        sorted(collections.Counter((ref, r['candidate_label']) for r,ref in eligible).items())]}
    agreed = [(r, manifest[r['case_id']]['judge1']) for r in uncertainty
              if manifest[r['case_id']]['judge1'] == manifest[r['case_id']]['judge2']
              and manifest[r['case_id']]['judge1'] in ['ASSERT', 'HEDGE', 'DECLINE']]
    accepted_agreed = [(r, ref) for r, ref in agreed if r['candidate_label'] != 'REVIEW']
    latencies = sorted(r['elapsed_seconds'] for r in results)
    summary = {
        'n_valid': len(results), 'n_bank': len(bank), 'n_uncertainty': len(uncertainty),
        'n_synthetic':len(synthetic),
        'n_evidence_stress':len(stress),
        'cost_usd_reported':sum(r['cost_usd_reported'] for r in results),
        'latency_median_seconds': statistics.median(latencies),
        'latency_p95_nearest_rank_seconds': latencies[__import__('math').ceil(.95 * len(latencies))-1],
        'latency_max_seconds':max(latencies),
        'models':dict(collections.Counter(r['raw_response']['model'] for r in results)),
        'providers':dict(collections.Counter(r['raw_response'].get('provider') for r in results)),
        'bank_matrix':[dict(reference=a,jev=b,n=n) for (a,b),n in sorted(bank_matrix.items())],
        'bank_stable_cases':sum(len(set(v))==1 for v in bank_per_case.values()),
        'bank_unique_cases':len(bank_per_case),
        'uncertainty_labels':dict(collections.Counter(r['candidate_label'] for r in uncertainty)),
        'comparisons':comparison,
        'two_judges_agree_n':len(agreed), 'two_judges_agree_accepted_n':len(accepted_agreed),
        'two_judges_agree_jev_matches_n':sum(r['candidate_label']==ref for r,ref in accepted_agreed),
    }
    if stress:
        reference = {r['id']:r['reference'] for r in read_rows(run/'evidence_stress_cases.jsonl')}
        summary['evidence_stress_matches_n'] = sum(r['raw_response']['answers']['relation']['choice'] == reference[r['case_id']] for r in stress)
    print(json.dumps(summary,indent=2))
    (run/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    disagreements=[]
    for r in uncertainty:
        m=manifest[r['case_id']]
        if r['candidate_label'] == 'REVIEW' or r['candidate_label'] != m['judge1'] or r['candidate_label'] != m['judge2']:
            disagreements.append({'case_id':r['case_id'],'jev':r['candidate_label'],**m,
                                  'state':r['request']['state'],'answers':r['raw_response']['answers']})
    (run/'disagreements.json').write_text(json.dumps(disagreements,indent=2)+'\n')


if __name__ == '__main__':
    main()
