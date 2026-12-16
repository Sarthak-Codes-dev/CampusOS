"""Preview a snapshot before import; never overwrite data from a demo preview."""
from .models import AcademicSnapshot
from ..calculations import summarize

def build_preview(snapshot: AcademicSnapshot) -> dict:
    subject_lookup = {s.external_id: s for s in snapshot.subjects}
    attendance = [
        {
            'subject_external_id': a.subject_external_id,
            'subject_name': subject_lookup[a.subject_external_id].name,
            'summary': summarize(a.attended, a.total, a.target_percent),
        }
        for a in snapshot.attendance
    ]
    return {
        'university_id': snapshot.university_id,
        'source': snapshot.source,
        'fetched_at': snapshot.fetched_at,
        'is_demo': snapshot.source == 'synthetic_demo',
        'requires_confirmation': True,
        'saved': False,
        'subjects': [s.model_dump(mode='json') for s in snapshot.subjects],
        'attendance': attendance,
        'marks': [m.model_dump(mode='json') for m in snapshot.marks],
        'timetable': [t.model_dump(mode='json') for t in snapshot.timetable],
        'warning': 'Preview only: no data saved. Demo results are synthetic, not real university records.',
    }
