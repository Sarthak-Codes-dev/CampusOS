import asyncio
from datetime import datetime, timezone
import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from app.main import app
from app.integrations.models import AcademicSnapshot
from app.integrations.connectors import DemoConnector
from app.integrations.service import build_preview

client = TestClient(app)

def test_universities_statuses():
    response = client.get('/api/v1/integrations/universities')
    assert response.status_code == 200
    universities = response.json()['universities']
    assert any(x['id']=='chandigarh-university' and x['availability']=='direct_sync_unavailable' for x in universities)

def test_demo_preview_is_not_real_or_persistent():
    response = client.post('/api/v1/integrations/demo/preview')
    assert response.status_code == 200
    result = response.json()
    assert result['is_demo'] is True and result['saved'] is False
    assert result['requires_confirmation'] is True
    assert result['attendance'][0]['summary']['classes_needed_to_target'] == 7
    assert len(result['subjects']) == 3

def test_unknown_university_not_found():
    assert client.get('/api/v1/integrations/universities/missing').status_code == 404
    assert client.get('/api/v1/integrations/connect/status/missing').status_code == 404

def test_direct_sync_is_not_misrepresented():
    status = client.get('/api/v1/integrations/connect/status/chandigarh-university').json()
    assert status['direct_sync_enabled'] is False

def test_invalid_subject_reference_rejected():
    with pytest.raises(ValidationError):
        AcademicSnapshot.model_validate({
            'university_id':'x','source':'demo','fetched_at':datetime.now(timezone.utc),
            'subjects':[{'external_id':'a','code':'AA','name':'Alpha'}],
            'attendance':[{'subject_external_id':'missing','attended':1,'total':2}],
        })

def test_invalid_attendance_rejected():
    with pytest.raises(ValidationError):
        AcademicSnapshot.model_validate({
            'university_id':'x','source':'demo','fetched_at':datetime.now(timezone.utc),
            'subjects':[{'external_id':'a','code':'AA','name':'Alpha'}],
            'attendance':[{'subject_external_id':'a','attended':8,'total':7}],
        })

def test_duplicate_subjects_rejected():
    with pytest.raises(ValidationError):
        AcademicSnapshot.model_validate({
            'university_id':'x','source':'demo','fetched_at':datetime.now(timezone.utc),
            'subjects':[{'external_id':'a','code':'AA','name':'Alpha'},{'external_id':'a','code':'BB','name':'Beta'}],
        })

def test_demo_connector_has_no_credentials():
    snapshot = asyncio.run(DemoConnector().fetch_snapshot())
    assert snapshot.source == 'synthetic_demo'
    assert all(a.attended <= a.total for a in snapshot.attendance)
    assert 'password' not in str(build_preview(snapshot)).lower()
