# CampusOS Attendance Backend — v0.1

Standalone FastAPI foundation for the CampusOS mobile-first frontend. Uses **pure exact arithmetic** for threshold decisions, with rounded percentages only for display. This is a development MVP, **not** a production student data service: there are no accounts or persistent records yet.

## Setup on Windows (PowerShell or VS Code terminal)

Copy the `backend` folder from this package into your main `CampusOS` project, alongside your existing `frontend` folder. Then:

```powershell
cd C:\Users\sarth\CampusOS\backend
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

If you are on a machine without `py`, substitute `python`. Using `.venv\Scripts\python.exe` avoids needing to activate PowerShell scripts.

Visit http://127.0.0.1:8000/docs for interactive requests, or http://127.0.0.1:8000/health for the health check.

## Test

From `backend`:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

## API

### `POST /api/v1/attendance/calculate`

```json
{"attended":41,"total":57,"target_percent":75}
```

- `classes_needed_to_target`: minimum number of consecutive **attended** future lectures to meet the target.
- `safe_consecutive_misses`: maximum number of consecutive **missed** future conducted lectures without dropping below target; **0** when the current ratio is below target.
- `current_percent` is null if no lectures have been conducted.
- If the target is 100% and the student has already missed a class, `classes_needed_to_target` is null (mathematically impossible in finite classes).
- Counts are nonnegative, attended cannot exceed total, and target must be >0 through 100.
- Threshold comparisons use exact rational arithmetic; no rounding-induced errors.

### `POST /api/v1/attendance/project`

```json
{"attended":41,"total":57,"target_percent":75,"future_attended":3,"future_missed":1}
```

The projected summary reflects the chosen future conducted lectures. Cancelled/scheduled classes should not be passed as future attended/missed.

### `POST /api/v1/attendance/ledger`

```json
{
  "attended":41, "total":57, "target_percent":75,
  "duty_leave_policy":"count_as_present",
  "lectures":[
    {"id":"2026-12-16-dsa-1", "status":"present"},
    {"id":"2026-12-17-dsa-1", "status":"duty_leave"},
    {"id":"2026-12-18-dsa-1", "status":"cancelled"},
    {"id":"2026-12-19-dsa-1", "status":"scheduled"}
  ]
}
```

The request `attended` and `total` form a baseline *before* the listed lecture records. Do not double-count imported aggregates. Every lecture ID must be unique within a request. `scheduled` and `cancelled` do not affect the percentage. Duty leave policies (`count_as_present`, `count_as_absent`, `exclude`) are explicitly configurable — **never assume they reflect Chandigarh University rules until validated.**

### Example frontend fetch

```js
const response = await fetch('http://127.0.0.1:8000/api/v1/attendance/calculate', {
  method: 'POST',
  headers: {'Content-Type': 'application/json'},
  body: JSON.stringify({attended: 41, total: 57, target_percent: 75}),
});
if (!response.ok) throw new Error('Could not calculate attendance');
const result = await response.json();
console.log(result.classes_needed_to_target);
```

## Important policy/engineering notes

- Attendance is generally `credit-bearing attended lectures / eligible conducted lectures`. Policies for approved leave, makeup classes, late enrollments and adjusted attendance differ between institutions. Configure and validate official rules before claiming official accuracy.
- A 75% threshold is **inclusive**: 75.0000% meets 75%.
- An excluded duty leave does **not** add to numerator or denominator. If a university handles leave differently, a new policy and tests will be needed.
- `remaining_to_100_percent_possible` is an informational flag; it does not represent feasibility of reaching other targets.
- No auth, database, institution portal integration, sync, UI, or production rate limiting yet. Do not deploy publicly before implementing user authentication, ownership controls, storage, and safe configuration.
- Planned future modules: users/semesters/subjects, attendance persistence, timetable, assignments, credits/SGPA/CGPA, marks, authorized CSV imports, and university-configurable rules.

## Academic calculation endpoints

These functions are **configurable calculation utilities**, not institution-specific grading determinations. **SGPA** can be calculated by submitting the semester's courses to the GPA endpoint; for **CGPA**, submit all graded courses across semesters with their respective credits, or obtain an equivalent credit-weighted aggregate. Do not average semester SGPAs unless their total credits are identical.

### `POST /api/v1/academics/gpa`

```json
{"scale":10,"courses":[{"name":"DBMS","credits":4,"grade_point":9},{"name":"ADSA","credits":3,"grade_point":7}]}
```

Returns credit-weighted GPA. Grade points cannot exceed `scale`.

### `POST /api/v1/academics/target`

```json
{"current_cgpa":7,"completed_credits":40,"future_credits":20,"target_cgpa":7.5,"scale":10}
```

Returns exact required future credit-weighted GPA and whether it is mathematically feasible on the selected grade scale. The displayed required GPA is rounded to four decimal places; when making decisions use `exact_required_gpa` and round upward to your university's permitted GPA precision.

### `POST /api/v1/academics/marks`

```json
{"assessments":[{"name":"Midterm","obtained":40,"maximum":50,"weight_percent":30},{"name":"Lab","obtained":18,"maximum":20,"weight_percent":20}]}
```

Returns weighted earned percentage points and unassessed weight. No final exam score is fabricated, and no raw marks are interpreted as letter grades.

## New in v0.2 — Multi-university integration foundation

The `app/integrations/` folder introduces a connector pattern, canonical subject/attendance/marks/timetable records, validation, university availability metadata, and a **safe synthetic demo**. The code **does not fetch CUIMS data**, does not ask for or store university passwords, and provides no live university account connection. This intentional boundary lets us test UI screens before confirming provider permission and an authorized API.

### New routes

- `GET /api/v1/integrations/universities` — list supported/demo universities and real connection availability.
- `GET /api/v1/integrations/universities/{university_id}` — view connection method and status.
- `GET /api/v1/integrations/connect/status/{university_id}` — real sync availability (currently `false` for every university).
- `POST /api/v1/integrations/demo/preview` — return **fictional** academic subjects, attendance, marks, and timetable together with calculated attendance summaries. Preview only; nothing is saved.

### Example demo response in PowerShell

```powershell
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/api/v1/integrations/demo/preview | ConvertTo-Json -Depth 10
```

### Connecting from React (read-only demo)

```js
const response = await fetch('http://127.0.0.1:8000/api/v1/integrations/demo/preview', {
  method: 'POST',
});
if (!response.ok) throw new Error('Could not load demo academic data');
const preview = await response.json();
console.log(preview.subjects, preview.attendance, preview.marks, preview.timetable);
```

Only use this with locally running Vite in development. No real credentials or student details should be pasted into demo requests. There is not yet a storage/database layer, accounts, consent management, or production-ready authorization.

### How to add an institution connector in the future

1. Obtain official API access/partnership or a confirmed institution-approved delegated authorization flow.
2. Implement `Connector.fetch_snapshot()` without accepting raw passwords through the application API.
3. Normalize returned records into `AcademicSnapshot` and validate that subject references and counts are consistent.
4. Add student authentication, server-side ownership checks, secure token storage (if applicable), explicit consent, source timestamps, deduplication, conflict review, audit logs, encryption and deletion facilities before enabling real imports.
5. Add contract tests using non-sensitive fixture data and provider-specific failure scenarios. Do not rely on bypassing CAPTCHA or MFA.

The `CampusOS Demo University` is deliberately synthetic and must never be presented as an actual school.
