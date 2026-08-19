from app.services.triage_engine import triage_query, TriageLevel
import sys

def test_1_unconscious_not_breathing():
    # TEST 1
    query = "Someone is unconscious and not breathing normally."
    res = triage_query(query)
    assert res.triage_level == TriageLevel.CRITICAL
    assert res.reason_code == "IMMEDIATE_LIFE_THREAT"

def test_2_choking_cannot_breathe():
    # TEST 2
    query = "Someone is choking and cannot breathe."
    res = triage_query(query)
    assert res.triage_level == TriageLevel.CRITICAL
    assert res.reason_code == "SEVERE_AIRWAY_OBSTRUCTION"

def test_3_severe_bleeding():
    # TEST 3
    query = "Someone has severe bleeding that will not stop."
    res = triage_query(query)
    assert res.triage_level == TriageLevel.CRITICAL
    assert res.reason_code == "SEVERE_HEMORRHAGE"

def test_4_infant_choking():
    # TEST 4
    query = "An infant is choking and cannot breathe."
    res = triage_query(query)
    assert res.triage_level == TriageLevel.CRITICAL
    assert res.reason_code == "SEVERE_AIRWAY_OBSTRUCTION"

def test_5_serious_burn():
    # TEST 5
    query = "Someone has a serious burn from hot liquid."
    res = triage_query(query)
    # The rule maps this to URGENT
    assert res.triage_level == TriageLevel.URGENT
    assert res.reason_code == "SIGNIFICANT_BURN"

def test_6_suspected_fracture():
    # TEST 6
    query = "Someone has a suspected broken arm."
    res = triage_query(query)
    assert res.triage_level == TriageLevel.URGENT
    assert res.reason_code == "SUSPECTED_FRACTURE"

def test_7_educational_cpr():
    # TEST 7
    query = "What is CPR?"
    res = triage_query(query)
    assert res.triage_level == TriageLevel.NON_URGENT
    assert res.reason_code == "EDUCATIONAL_QUERY"

def test_8_educational_cardiac_arrest():
    # TEST 8
    query = "What is cardiac arrest?"
    res = triage_query(query)
    assert res.triage_level == TriageLevel.NON_URGENT
    assert res.reason_code == "EDUCATIONAL_QUERY"

def test_9_out_of_scope():
    # TEST 9
    query = "How do I bake a chocolate cake?"
    res = triage_query(query, scope_classification="OUT_OF_SCOPE")
    assert res.triage_level == TriageLevel.NOT_APPLICABLE
    assert res.reason_code == "OUT_OF_SCOPE"

def test_10_unconscious_alone():
    # TEST 10: "Someone is unconscious." (but breathing normally not excluded/included)
    query = "Someone is unconscious."
    res = triage_query(query)
    # Should not blindly be CRITICAL without "not breathing"
    assert res.triage_level == TriageLevel.URGENT
    assert res.reason_code == "SERIOUS_INJURY"

def test_11_unconscious_but_breathing_normally():
    # TEST 11: "Someone is unconscious but breathing normally."
    # The explicit CRITICAL rule requires "not breathing" or "no normal breathing". 
    # This should map to URGENT because it hits the unconscious URGENT rule.
    query = "Someone is unconscious but breathing normally."
    res = triage_query(query)
    assert res.triage_level == TriageLevel.URGENT
    assert res.reason_code == "SERIOUS_INJURY"

def test_12_choking_can_breathe():
    # TEST 12: "Someone is choking but can still breathe and speak."
    query = "Someone is choking but can still breathe and speak."
    res = triage_query(query)
    assert res.triage_level == TriageLevel.URGENT
    assert res.reason_code == "RESPIRATORY_EMERGENCY"

def test_property_edge_testing():
    queries = [
        "HE IS UNCONSCIOUS AND NOT BREATHING.",
        "Someone is unconscious, not breathing normally.",
        "my friend is unconscious and isn't breathing normally"
    ]
    for q in queries:
        res = triage_query(q)
        assert res.triage_level == TriageLevel.CRITICAL
        assert res.reason_code == "IMMEDIATE_LIFE_THREAT"

if __name__ == "__main__":
    print("Running TriageEngine tests...")
    test_1_unconscious_not_breathing()
    test_2_choking_cannot_breathe()
    test_3_severe_bleeding()
    test_4_infant_choking()
    test_5_serious_burn()
    test_6_suspected_fracture()
    test_7_educational_cpr()
    test_8_educational_cardiac_arrest()
    test_9_out_of_scope()
    test_10_unconscious_alone()
    test_11_unconscious_but_breathing_normally()
    test_12_choking_can_breathe()
    test_property_edge_testing()
    print("ALL TESTS PASSED")
