# CampusOS — local CUIMS attendance test

This add-on works with the existing CampusOS backend v0.2 (`app/calculations.py`). It does not replace the backend or modify the frontend. It is an interactive read-only experiment, not a production integration or a university-approved connector. Only use it with your own account where university policy permits local extraction. If automation is prohibited or blocked, stop rather than bypassing restrictions.

## Windows PowerShell

Copy `cuims_live_test.py` and optionally `test_cuims_live.py` into the `CampusOS/backend` folder. From that directory:

```powershell
# If your backend virtual environment doesn't exist yet:
py -m venv .venv
# Install existing backend requirements if not done:
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip install playwright
.\.venv\Scripts\python.exe -m playwright install chromium
.\.venv\Scripts\python.exe cuims_live_test.py
```

Enter `y` if the test is permitted. A separate Chromium window will open the official CUIMS portal. Sign in normally, completing any required verification yourself. Navigate to My Attendance and select the desired academic session. When the attendance table appears, return to the terminal and press Enter. The program reads the displayed table, validates the data, and calculates safe absences and required attendance using the existing backend engine. To capture fresh data, refresh the official page normally and press Enter again. Enter `q` to close the browser and finish.

You do not need to run FastAPI or Vite for this test. The script uses a temporary browser context; it does not request your UID/password, export cookies, tokens, or browser storage, or write raw HTML. It only reads the recognized attendance table in the official student attendance page. No programmatic login, automated polling, hidden endpoint requests, CAPTCHA bypass or cloud upload is implemented. The browser may still process credentials and session cookies normally to sign in to the university.

By default no attendance snapshot is written. If you want to save a local copy explicitly:

```powershell
.\.venv\Scripts\python.exe cuims_live_test.py --save --target 75
```

The file `.campusos-private/cuims-attendance.json` is overwritten on each successful capture, contains academic records (not login secrets), is unencrypted, and is ignored by Git using a local ignore file. Keep it private and delete it when no longer needed. The script does not verify your semester beyond your own selection on the website. Never share raw portal responses, cookies, tokens, or passwords. If reporting an error, share only sanitized output.

## Calculation policy

Use the portal's Eligible Attended and Eligible Delivered counts directly; do not subtract leave a second time. Exact fractions determine eligibility. A zero denominator gives N/A, not 0%. Future classes are assumed to be ordinary eligible units. The default target is configurable and is not an assertion of official rules. Reported percentage discrepancies are flagged; a snapshot with a discrepancy should be checked before use. No lecture-count forecast guarantees actual eligibility.

## Tests and limitations

Run `python -m pytest -q test_cuims_live.py tests` in the backend environment (pytest and Chromium must be installed). A local browser test uses a synthetic HTML table based on observed column labels; it does not contact CUIMS. The actual markup, policy permission, and sign-in experience have not been verified. The selector intentionally fails if the expected page or table cannot be identified; no authentication workaround is provided. Marks, results, timetable, persistence to Supabase, and production mobile integration are out of scope for this test.
