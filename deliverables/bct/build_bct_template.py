"""Crossdock NSP BCT scenario matrix: crossdock_bct_spec.json -> two workbooks.

The builder is the bct-generator skill (.claude/skills/bct-generator/scripts/build_bct.py).
Output (same folder):
  BCT_Scenario_Template.xlsx        with the Crossdock scenarios (Normal and Abnormal)
  BCT_Scenario_Template_Blank.xlsx  same columns, rows left empty
Run: python3 deliverables/bct/build_bct_template.py
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / '.claude/skills/bct-generator/scripts'))
from build_bct import build  # noqa: E402

SPEC = HERE / 'crossdock_bct_spec.json'

if __name__ == '__main__':
    build(SPEC, HERE / 'BCT_Scenario_Template.xlsx')
    build(SPEC, HERE / 'BCT_Scenario_Template_Blank.xlsx', blank=True)
