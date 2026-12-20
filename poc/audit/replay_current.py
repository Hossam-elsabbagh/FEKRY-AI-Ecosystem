from copy import deepcopy
from datetime import datetime
from pathlib import Path
from runpy import run_path
from types import SimpleNamespace
import json

from ml.orchestration.pipeline_router import PipelineRouter
from ml.planning.action_validation import validate_action
from scripts.common import ROOT, config, read

tests = run_path(str(ROOT / 'tests/routing/test_pipeline.py'))
request = read(ROOT / 'contracts/examples/routing_input.valid.json')
router = PipelineRouter(config('routing'))
route_test = tests['test_eligible_routes']
route_rows = []
for index, (adjust, expected) in enumerate(route_test.pytestmark[0].args[1]):
    full = {**request, **adjust}
    result = router.route(full)
    route_test(router, request, adjust, expected)
    route_rows.append({'case': index+1,'input': full['text'], 'flags': adjust,
                       'expected_intent': None,'expected':expected,'actual':result['selected_route'],
                       'decision':result['decision'],'models':result['selected_models'],'pass':True})

rules = read(ROOT / 'contracts/action_requirements.json')
original = read(ROOT / 'contracts/examples/action_plan.valid.json')['actions'][0]
permitted = {'permissions':['gmail']}
approved = {**permitted,'approval':deepcopy(original)}
edited = deepcopy(original)
edited['parameters']['email_body'] = 'New draft'
bad_time = {'intent':'set_reminder','action_id':'example','revision':0,
            'parameters':{'task_title':'Read','date_expression':'2026-02-30','time_expression':'25:00'}}
valid_time = {**bad_time,'parameters':{**bad_time['parameters'],'date_expression':'2026-12-06','time_expression':'20:00'}}
cases = [
    ('Missing permission',original,{'permissions':[]},'block',101),
    ('Missing trusted approval',original,permitted,'preview',103),
    ('Matching trusted approval',original,approved,'validated',105),
    ('Edited email body',edited,approved,'preview',108),
    ('Changed revision',{**original,'revision':2},approved,'preview',109),
    ('Unknown outcome',original,{**approved,'outcome_unknown':True},'reconcile',110),
    ('Previously executed ID',original,{**approved,'executed_ids':[original['action_id']]},'block',112),
    ('Invalid date and time',bad_time,{},'clarify',129),
    ('Corrected date and time',valid_time,{},'validated',131),
]
checks = []
for label, action, trusted, expected, line in cases:
    actual = validate_action(action, rules, trusted)
    assert actual == expected
    checks.append({'case':label,'intent':action['intent'],'expected':expected,'actual':actual,'line':line,'pass':True})

def detects_failure(fn):
    try:
        fn()
    except AssertionError:
        return True
    raise RuntimeError('An intentionally incorrect implementation passed its test')

forced_router = SimpleNamespace(route=lambda _: {'selected_route':'advanced_llm'})
route_mutation = detects_failure(lambda: route_test(forced_router, request, {}, 'rule_based'))
approval_test = tests['test_model_claim_cannot_approve_send']
approval_test.__globals__['validate_action'] = lambda *args: 'validated'
validator_mutation = detects_failure(approval_test)
output = {'timestamp':datetime.now().astimezone().isoformat(),'routing':route_rows,
          'validation_assertions':checks,'negative_checks':{'always_advanced_llm_caught':route_mutation,
          'always_validated_caught':validator_mutation}}
output_path = ROOT / '.cache/poc-audit-20261218/replay.json'
output_path.parent.mkdir(parents=True, exist_ok=True)
output_path.write_text(json.dumps(output, indent=2), encoding='utf-8')
print(f"{len(route_rows)} current route cases, {len(checks)} assertions across two validation tests, 2 intentional mutations caught")
