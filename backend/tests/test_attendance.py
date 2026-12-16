from decimal import Decimal
from fractions import Fraction
import random
from fastapi.testclient import TestClient
from app.calculations import summarize, project
from app.main import app

client = TestClient(app)
T = Decimal('75')


def test_common_case():
    s = summarize(41, 57, T)
    assert s['current_percent'] == round(4100/57, 4)
    assert s['classes_needed_to_target'] == 7
    assert s['safe_consecutive_misses'] == 0


def test_exact_threshold_and_near_threshold():
    assert summarize(3, 4, T)['safe_consecutive_misses'] == 0
    assert summarize(74, 100, T)['classes_needed_to_target'] == 4
    assert summarize(75, 100, T)['classes_needed_to_target'] == 0
    assert summarize(100, 100, T)['safe_consecutive_misses'] == 33


def test_empty_and_unachievable():
    s = summarize(0, 0, T)
    assert s['current_percent'] is None and s['classes_needed_to_target'] == 1
    assert summarize(0, 3, Decimal(100))['classes_needed_to_target'] is None
    assert summarize(0, 0, Decimal(100))['classes_needed_to_target'] == 1
    assert summarize(5, 5, Decimal(100))['safe_consecutive_misses'] == 0


def test_project_counts():
    p = project(41, 57, T, 2, 1)['projected']
    assert (p['attended'], p['total']) == (43, 60)


def test_property_fuzz_minimal_needed_and_maximal_misses():
    rng = random.Random(42)
    for _ in range(12000):
        total = rng.randint(1, 500)
        attended = rng.randint(0, total)
        target = Decimal(rng.choice(['60', '66.6667', '70', '75', '80', '85', '90', '95', '99.99', '100']))
        q = Fraction(target) / 100
        s = summarize(attended, total, target)
        n = s['classes_needed_to_target']
        if n is not None:
            assert Fraction(attended+n, total+n) >= q
            if n > 0:
                assert Fraction(attended+n-1, total+n-1) < q
        if s['meets_target']:
            m = s['safe_consecutive_misses']
            assert Fraction(attended, total+m) >= q
            assert Fraction(attended, total+m+1) < q
        else:
            assert s['safe_consecutive_misses'] == 0


def test_api_validates_counts_and_targets():
    assert client.get('/health').status_code == 200
    assert client.post('/api/v1/attendance/calculate', json={'attended': 41, 'total': 57}).status_code == 200
    for payload in [{'attended': 11, 'total': 10}, {'attended': -1, 'total': 10}, {'attended': 1, 'total': 10, 'target_percent': 101}]:
        assert client.post('/api/v1/attendance/calculate', json=payload).status_code == 422


def test_ledger_status_and_leave_policies():
    base = {'attended': 4, 'total': 6, 'lectures': [
        {'id':'a', 'status':'present'}, {'id':'b', 'status':'absent'},
        {'id':'c', 'status':'duty_leave'}, {'id':'d', 'status':'cancelled'},
        {'id':'e', 'status':'scheduled'}]}
    expected = {'count_as_present': (6, 9), 'count_as_absent': (5, 9), 'exclude': (5, 8)}
    for policy, pair in expected.items():
        response = client.post('/api/v1/attendance/ledger', json={**base, 'duty_leave_policy': policy})
        assert response.status_code == 200
        s = response.json()['summary']
        assert (s['attended'], s['total']) == pair
    duplicate = {**base, 'lectures':[{'id':'a','status':'present'}, {'id':'a','status':'absent'}]}
    assert client.post('/api/v1/attendance/ledger',json=duplicate).status_code == 422
