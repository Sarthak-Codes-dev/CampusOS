from fastapi.testclient import TestClient
from app.main import app
client = TestClient(app)


def test_credit_weighted_gpa():
    r=client.post('/api/v1/academics/gpa',json={'courses':[
        {'name':'DBMS','credits':4,'grade_point':9},
        {'name':'ADSA','credits':3,'grade_point':7}]})
    assert r.status_code==200
    assert r.json()['gpa']==8.1429
    assert r.json()['total_credits']==7


def test_gpa_scale_rejection():
    r=client.post('/api/v1/academics/gpa',json={'courses':[{'name':'X','credits':3,'grade_point':11}]})
    assert r.status_code==422


def test_target_gpa():
    r=client.post('/api/v1/academics/target',json={
        'current_cgpa':7,'completed_credits':40,'future_credits':20,'target_cgpa':7.5})
    assert r.status_code==200
    assert r.json()['minimum_future_gpa']==8.5
    r2=client.post('/api/v1/academics/target',json={
        'current_cgpa':2,'completed_credits':60,'future_credits':10,'target_cgpa':9})
    assert r2.json()['mathematically_feasible'] is False


def test_weighted_marks():
    r=client.post('/api/v1/academics/marks',json={'assessments':[
        {'name':'Midterm','obtained':40,'maximum':50,'weight_percent':30},
        {'name':'Lab','obtained':18,'maximum':20,'weight_percent':20}]})
    assert r.status_code==200
    assert r.json()['earned_percentage_points']==42
    assert r.json()['remaining_weight_percent']==50


def test_invalid_weights():
    r=client.post('/api/v1/academics/marks',json={'assessments':[
        {'name':'Midterm','obtained':40,'maximum':50,'weight_percent':70},
        {'name':'Lab','obtained':18,'maximum':20,'weight_percent':40}]})
    assert r.status_code==422
