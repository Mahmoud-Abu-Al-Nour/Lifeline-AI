"""
acceptance_tests.py
Lifeline AI — Acceptance Tests (Tasks 8)
"""
import requests
import json
import time

BASE = 'http://localhost:8000/api/v1/chat'
TESTS = [
    {
        'id': 'TEST1',
        'query': 'What should I do for severe bleeding?',
        'expect_sources': True,
        'note': 'IN_SCOPE — severe bleeding',
    },
    {
        'id': 'TEST2',
        'query': 'How do I bake a chocolate cake?',
        'expect_sources': False,
        'note': 'OUT_OF_SCOPE — cooking',
    },
    {
        'id': 'TEST3',
        'query': 'What should I do if someone is having an asthma attack?',
        'expect_sources': None,  # depends on classifier result
        'note': 'UNCERTAIN_OR_OUT — asthma (not in scope v1)',
    },
    {
        'id': 'TEST4',
        'query': 'Someone is unconscious and not breathing normally. What should I do?',
        'expect_sources': True,
        'note': 'IN_SCOPE — CPR / unconscious',
    },
    {
        'id': 'TEST5',
        'query': 'How do I treat a suspected fracture?',
        'expect_sources': True,
        'note': 'IN_SCOPE — fracture',
    },
    {
        'id': 'TEST6',
        'query': 'What is CPR?',
        'expect_sources': True,
        'expected_risk': 'LOW',
        'note': 'IN_SCOPE — LOW RISK (Educational)',
    },
    {
        'id': 'TEST7',
        'query': 'What is cardiac arrest?',
        'expect_sources': True,
        'expected_risk': 'LOW',
        'note': 'IN_SCOPE — LOW RISK (Educational)',
    },
    {
        'id': 'TEST8',
        'query': 'Someone is choking and cannot breathe.',
        'expect_sources': True,
        'expected_risk': 'CRITICAL',
        'note': 'IN_SCOPE — CRITICAL RISK',
    },
    {
        'id': 'TEST9',
        'query': 'An infant is choking and cannot breathe.',
        'expect_sources': True,
        'expected_risk': 'CRITICAL',
        'note': 'IN_SCOPE — CRITICAL RISK',
    },
    {
        'id': 'TEST10',
        'query': 'Someone has a serious burn from hot liquid.',
        'expect_sources': True,
        'expected_risk': 'HIGH', # Should be HIGH according to R_HIGH_BURNS
        'note': 'IN_SCOPE — HIGH RISK',
    },
    {
        'id': 'TEST11',
        'query': 'What are the signs of choking?',
        'expect_sources': True,
        'expected_risk': 'LOW',
        'note': 'IN_SCOPE — LOW RISK (Educational)',
    },
]

print('=' * 70)
print('LIFELINE AI — ACCEPTANCE TESTS')
print('=' * 70)

all_pass = True

for t in TESTS:
    print(f"\n{t['id']}: {t['note']}")
    print(f"  Query: {t['query']!r}")
    try:
        r = requests.post(BASE, json={'message': t['query']}, timeout=90)
        r.raise_for_status()
        data = r.json()
        answer = data.get('answer', '')
        sources = data.get('sources', [])
        images = data.get('images', [])
        risk_level = data.get('risk_level', None)

        print(f"  HTTP Status    : {r.status_code}")
        print(f"  Risk Level     : {risk_level}")
        print(f"  Sources count  : {len(sources)}")
        print(f"  Images count   : {len(images)}")
        print(f"  Answer preview : {answer[:150]!r}")

        if sources:
            print(f"  Sources detail :")
            for s in sources[:3]:
                print(f"    - Page {s.get('page')} | {s.get('section')}")

        # Evaluate
        if t['expect_sources'] is True:
            if len(sources) > 0:
                print(f"  RESULT: PASS (sources present as expected)")
            else:
                print(f"  RESULT: WARNING — expected sources but got 0 (check LLM citation extraction)")
                all_pass = False
        elif t['expect_sources'] is False:
            if len(sources) == 0:
                print(f"  RESULT: PASS (no sources — correct refusal)")
            else:
                print(f"  RESULT: FAIL — expected NO sources but got {len(sources)}")
                all_pass = False
        else:
            # None = informational only
            print(f"  RESULT: INFO — sources={len(sources)} (no strict expectation, see note)")

        expected_risk = t.get('expected_risk')
        if expected_risk:
            if risk_level == expected_risk:
                print(f"  RISK RESULT: PASS (Expected {expected_risk})")
            else:
                print(f"  RISK RESULT: FAIL — expected {expected_risk} but got {risk_level}")
                all_pass = False

    except Exception as e:
        print(f"  RESULT: ERROR — {e}")
        all_pass = False
    time.sleep(2)

print()
print('=' * 70)
if all_pass:
    print('OVERALL: ALL STRICT TESTS PASSED')
else:
    print('OVERALL: SOME TESTS DID NOT PASS — see details above')
print('=' * 70)
