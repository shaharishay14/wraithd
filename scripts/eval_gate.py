"""
The eval gate: fails (exit 1) when a task that passes in the baseline doesn't pass in this report.

    python scripts/eval_gate.py eval-results/report.json            # check
    python scripts/eval_gate.py eval-results/report.json --update   # make this report the new baseline

The baseline (scripts/eval_baseline.json) is the list of tasks that pass today. A task passes only if every run of
it, on every model, passed. Newly passing tasks don't fail the gate: it says to run --update so they're kept.
"""

import argparse
import json
import sys
from pathlib import Path

BASELINE = Path(__file__).with_name('eval_baseline.json')


def passing_tasks(report: dict) -> set[str]:
    by_task: dict[str, bool] = {}
    for result in report['results']:
        by_task[result['task']] = by_task.get(result['task'], True) and result['passed'] is True
    return {task for task, passed in by_task.items() if passed}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n')[0].strip())
    parser.add_argument('report', type=Path, help='report.json from python -m wraithd.evals')
    parser.add_argument('--baseline', type=Path, default=BASELINE)
    parser.add_argument('--update', action='store_true', help='write this report as the new baseline')
    args = parser.parse_args(argv)

    report = json.loads(args.report.read_text())
    if report.get('stopped'):
        print(f'FAIL: the eval run stopped early ({report["stopped"]}), so its score means nothing.')
        return 1
    now = passing_tasks(report)
    print(f'Eval score: {len(now)}/{len(report["tasks"])} tasks pass.')

    if args.update:
        args.baseline.write_text(json.dumps({'passing': sorted(now)}, indent=1) + '\n')
        print(f'Wrote {len(now)} passing tasks to {args.baseline}.')
        return 0

    before = set(json.loads(args.baseline.read_text())['passing'])
    regressed = sorted(before - now)
    improved = sorted(now - before)
    for task in regressed:
        why = report.get('skipped', {}).get(task) or 'fails now'
        print(f'  REGRESSED  {task}: passed in the baseline, {why}')
    for task in improved:
        print(f'  improved   {task}: passes now, not in the baseline')
    if regressed:
        print(f'FAIL: {len(regressed)} task(s) regressed (baseline {len(before)}, now {len(now)}).')
        return 1
    if improved:
        print('PASS, and better: run with --update and commit the baseline so these stay passing.')
    else:
        print(f'PASS: no regressions against the baseline ({len(before)} tasks).')
    return 0


if __name__ == '__main__':
    sys.exit(main())
