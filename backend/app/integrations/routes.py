"""Public metadata and demo preview routes; no student credentials or real records."""
from fastapi import APIRouter, HTTPException
from .connectors import UNIVERSITIES, CONNECTORS
from .service import build_preview

router = APIRouter(prefix='/api/v1/integrations', tags=['University integrations'])

@router.get('/universities')
def list_universities():
    return {'universities': [u.model_dump(mode='json') for u in UNIVERSITIES]}

@router.get('/universities/{university_id}')
def university_details(university_id: str):
    university = next((u for u in UNIVERSITIES if u.id == university_id), None)
    if university is None:
        raise HTTPException(status_code=404, detail='Unknown university')
    return university.model_dump(mode='json')

@router.post('/demo/preview')
async def preview_demo():
    snapshot = await CONNECTORS['campusos-demo'].fetch_snapshot()
    return build_preview(snapshot)

@router.get('/connect/status/{university_id}')
def connection_status(university_id: str):
    university = next((u for u in UNIVERSITIES if u.id == university_id), None)
    if university is None:
        raise HTTPException(status_code=404, detail='Unknown university')
    return {
        'university_id': university.id,
        'status': university.availability,
        'direct_sync_enabled': False,
        'explanation': university.explanation,
        'next_step': 'Use demo preview for development; authorized real connectors are not available yet.',
    }
