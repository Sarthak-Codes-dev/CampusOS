from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .calculations import project, summarize
from .schemas import BaseAttendance, ProjectionRequest, LedgerRequest, LectureStatus, LeavePolicy, GPARequest, CGPATargetRequest, MarksRequest
from .academics import weighted_gpa, target_future_gpa, marks_total
from .integrations.routes import router as integrations_router

app = FastAPI(
    title='CampusOS Attendance API',
    description='Exact attendance, bunk and lecture-ledger calculations; stateless dev MVP.',
    version='0.2.0',
)

# Local Vite development origins only. Configure deployment origins explicitly later.
app.add_middleware(
    CORSMiddleware,
    allow_origins=['http://localhost:5173', 'http://127.0.0.1:5173',
                   'http://localhost:5174', 'http://127.0.0.1:5174'],
    allow_credentials=False,
    allow_methods=['GET', 'POST'],
    allow_headers=['Content-Type'],
)


app.include_router(integrations_router)


@app.get('/health')
def health():
    return {'status': 'ok', 'service': 'CampusOS attendance API'}


@app.post('/api/v1/attendance/calculate')
def calculate(payload: BaseAttendance):
    return summarize(payload.attended, payload.total, payload.target_percent)


@app.post('/api/v1/attendance/project')
def calculate_projection(payload: ProjectionRequest):
    return project(payload.attended, payload.total, payload.target_percent,
                   payload.future_attended, payload.future_missed)


@app.post('/api/v1/attendance/ledger')
def calculate_ledger(payload: LedgerRequest):
    attended, total = payload.attended, payload.total
    status_counts = {status.value: 0 for status in LectureStatus}
    for lecture in payload.lectures:
        status_counts[lecture.status.value] += 1
        if lecture.status == LectureStatus.present:
            attended += 1
            total += 1
        elif lecture.status == LectureStatus.absent:
            total += 1
        elif lecture.status == LectureStatus.duty_leave:
            if payload.duty_leave_policy == LeavePolicy.count_as_present:
                attended += 1
                total += 1
            elif payload.duty_leave_policy == LeavePolicy.count_as_absent:
                total += 1
            # exclude: neither numerator nor denominator grows
        # Cancelled and scheduled are not conducted lectures.

    return {
        'summary': summarize(attended, total, payload.target_percent),
        'baseline': {'attended': payload.attended, 'total': payload.total},
        'lecture_status_counts': status_counts,
        'duty_leave_policy': payload.duty_leave_policy.value,
        'note': 'Duty leave handling is a configured assumption, not a university policy determination.',
    }


@app.post('/api/v1/academics/gpa')
def gpa(payload: GPARequest):
    return weighted_gpa(payload.courses, payload.scale)


@app.post('/api/v1/academics/target')
def gpa_target(payload: CGPATargetRequest):
    return target_future_gpa(payload.current_cgpa, payload.completed_credits,
                             payload.future_credits, payload.target_cgpa, payload.scale)


@app.post('/api/v1/academics/marks')
def marks(payload: MarksRequest):
    return marks_total(payload.assessments)
