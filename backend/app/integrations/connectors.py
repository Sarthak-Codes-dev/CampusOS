"""Allowed sources, with an intentionally non-operational university adapter.

No university password is requested, transmitted, stored, or used here.
Future connectors must use institution-approved authorization methods.
"""
from abc import ABC, abstractmethod
from datetime import datetime, timezone
from .models import AcademicSnapshot, University, ConnectionMode

UNIVERSITIES = [
    University(id='campusos-demo', name='CampusOS Demo University', connection_mode=ConnectionMode.demo,
               availability='demo_available', explanation='Safe synthetic data for designing and testing.'),
    University(id='chandigarh-university', name='Chandigarh University', connection_mode=ConnectionMode.manual,
               availability='direct_sync_unavailable', explanation='CUIMS direct sync requires a verified, authorized access method.'),
    University(id='other', name='Other university', connection_mode=ConnectionMode.manual,
               availability='manual_only', explanation='University-specific authorization is not configured.'),
]

class Connector(ABC):
    @abstractmethod
    async def fetch_snapshot(self) -> AcademicSnapshot:
        """Fetch an authorized academic snapshot; no raw credentials passed around."""

class DemoConnector(Connector):
    async def fetch_snapshot(self) -> AcademicSnapshot:
        # Values are entirely invented; never present as real university data.
        return AcademicSnapshot.model_validate({
            'university_id': 'campusos-demo',
            'source': 'synthetic_demo',
            'fetched_at': datetime.now(timezone.utc),
            'subjects': [
                {'external_id':'demo-dbms','code':'CS201','name':'Database Management','credits':4},
                {'external_id':'demo-adsa','code':'CS202','name':'Advanced Data Structures','credits':3},
                {'external_id':'demo-java','code':'CS203','name':'Java Programming','credits':4},
            ],
            'attendance': [
                {'subject_external_id':'demo-dbms','attended':41,'total':57},
                {'subject_external_id':'demo-adsa','attended':45,'total':55},
                {'subject_external_id':'demo-java','attended':30,'total':40},
            ],
            'marks': [
                {'subject_external_id':'demo-dbms','assessment_id':'midterm-1','name':'Midterm 1','obtained':23,'maximum':30},
                {'subject_external_id':'demo-adsa','assessment_id':'midterm-1','name':'Midterm 1','obtained':25,'maximum':30},
            ],
            'timetable': [
                {'subject_external_id':'demo-dbms','weekday':0,'starts_at':'09:30','ends_at':'10:30','room':'A-205'},
                {'subject_external_id':'demo-adsa','weekday':1,'starts_at':'10:30','ends_at':'11:30','room':'B-302'},
                {'subject_external_id':'demo-java','weekday':2,'starts_at':'11:30','ends_at':'12:30','room':'Lab-104'},
            ],
        })

CONNECTORS: dict[str, Connector] = {'campusos-demo': DemoConnector()}
