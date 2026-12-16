"""CampusOS local, interactive CUIMS attendance proof of concept.
Run from the CampusOS backend folder. No password or session export.
Only use on your own account if your university permits this local test.
"""
from __future__ import annotations

import argparse
import json
import re
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path
from urllib.parse import urlsplit

from app.calculations import summarize, target_fraction

PORTAL = 'https://uims.cuchd.in/'
ATTENDANCE_PATH = '/frmstudentcoursewiseattendancesummary.aspx'
FIELDS = {
    'coursecode': 'course_code', 'title': 'subject_name',
    'totaldelv': 'total_delivered', 'totalattd': 'total_attended',
    'idl': 'idl', 'adl': 'adl', 'vdl': 'vdl',
    'medicalleave': 'medical_leave', 'eligibledelivered': 'eligible_delivered',
    'eligibleattended': 'eligible_attended', 'eligiblepercentage': 'eligible_percentage',
}
COUNT_FIELDS = ('total_delivered', 'total_attended', 'idl', 'adl', 'vdl',
                'medical_leave', 'eligible_delivered', 'eligible_attended')


def is_attendance_page(url: str) -> bool:
    try:
        p = urlsplit(url)
        return (p.scheme == 'https' and p.hostname == 'students.cuchd.in'
                and p.port in (None, 443) and not p.username and not p.password
                and p.path.casefold() == ATTENDANCE_PATH)
    except ValueError:
        return False


# Select only the recognized academic table. Do not collect headers, cookies,
# hidden inputs, the full HTML, browser storage or unrelated personal data.
EXTRACT = r'''(required) => {
  const norm = s => s.toLowerCase().replace(/[^a-z0-9]/g, '');
  const visible = e => e.getClientRects().length > 0 && getComputedStyle(e).visibility === 'visible';
  const matches = [];
  for (const table of document.querySelectorAll('table')) {
    if (!visible(table)) continue;
    const rows = Array.from(table.rows).filter(visible);
    const headerIndex = rows.findIndex(r => {
      const h = Array.from(r.cells).map(c => norm(c.innerText));
      return required.every(k => h.includes(k)) && required.every(k => h.filter(x => x === k).length === 1);
    });
    if (headerIndex < 0) continue;
    const headers = Array.from(rows[headerIndex].cells).map(c => norm(c.innerText));
    const indexes = required.map(k => headers.indexOf(k));
    const data = [];
    for (const row of rows.slice(headerIndex + 1)) {
      const cells = Array.from(row.cells);
      if (cells.length !== headers.length) continue;
      const values = indexes.map(i => cells[i].innerText.trim());
      if (values.every(v => !v)) continue;
      data.push(Object.fromEntries(required.map((k,i) => [k, values[i]])));
    }
    matches.push(data);
  }
  return matches;
}'''


def extract_tables(page):
    matches = page.evaluate(EXTRACT, list(FIELDS))
    if len(matches) != 1 or not matches[0]:
        raise ValueError('Expected exactly one nonempty visible CUIMS attendance table. Check that the correct session and table are loaded.')
    return matches[0]


def normalize_rows(rows, target=Decimal('75')):
    target_fraction(target)
    if not rows:
        raise ValueError('No attendance rows found.')
    records = []
    seen = set()
    for i, row in enumerate(rows, 1):
        try:
            r = {name: str(row[key]).strip() for key, name in FIELDS.items()}
            if not r['course_code'] or not r['subject_name']:
                raise ValueError('Missing subject identifier or name.')
            if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._/ -]{0,79}', r['course_code']):
                raise ValueError('Unexpected course code.')
            code = r['course_code'].casefold()
            if code in seen:
                raise ValueError('Duplicate course code; refusing to guess which row is correct.')
            seen.add(code)
            for k in COUNT_FIELDS:
                if not re.fullmatch(r'[0-9]+', r[k]):
                    raise ValueError(f'Invalid count for {k}.')
                r[k] = int(r[k])
            a, t = r['eligible_attended'], r['eligible_delivered']
            if r['total_attended'] > r['total_delivered'] or a > t or t > r['total_delivered']:
                raise ValueError('Inconsistent lecture counts.')
            reported = Decimal(r['eligible_percentage'].rstrip('%').strip())
            if not reported.is_finite() or not 0 <= reported <= 100:
                raise ValueError('Invalid reported percentage.')
            r['eligible_percentage'] = float(reported)
            expected = (Decimal(100)*a/t).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP) if t else None
            r['percentage_matches'] = (abs(expected-reported) <= Decimal('0.01')) if expected is not None else None
            r['calculation'] = summarize(a, t, target)
            # The portal's eligible counts are the baseline. Do not subtract VDL twice.
            records.append(r)
        except (KeyError, TypeError, ValueError, InvalidOperation) as exc:
            raise ValueError(f'Attendance row {i} failed validation: {exc}') from None
    return records


def display(records):
    print('\nCOURSE CODE       ELIGIBLE     CURRENT     SAFE MISSES   NEEDED')
    for r in records:
        c = r['calculation']
        pct = 'N/A' if c['current_percent'] is None else f"{c['current_percent']:.2f}%"
        needed = c['classes_needed_to_target']
        needed = 'Impossible' if needed is None else str(needed)
        note = ' [check portal percentage]' if r['percentage_matches'] is False else ''
        print(f"{r['course_code']:<17} {c['attended']:>3}/{c['total']:<7} {pct:>8} {c['safe_consecutive_misses']:>12} {needed:>10}{note}")
    print('\nSafe misses and classes needed assume future lectures count normally.\nN/A means no eligible lectures yet; check whether attendance applies to that subject.')


def save_snapshot(records, target):
    # Only create a local snapshot when explicitly requested. Ignore all files
    # here in Git, including temporary files. Not an encrypted data store.
    directory = Path(__file__).resolve().parent / '.campusos-private'
    directory.mkdir(exist_ok=True)
    (directory / '.gitignore').write_text('*\n', encoding='utf-8')
    path = directory / 'cuims-attendance.json'
    temp = directory / 'cuims-attendance.tmp'
    data = {'source': 'CUIMS', 'captured_at_utc': datetime.now(timezone.utc).isoformat(),
            'target_percent': float(target), 'subjects': records}
    temp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding='utf-8')
    temp.replace(path)
    print('Saved local academic snapshot: .campusos-private/cuims-attendance.json')
    print('Do not share or force-add this private file to Git.')


def describe_browser_error(exc):
    # Never print the raw exception: Playwright errors can include private URLs.
    message = str(exc).lower()
    categories = (
        ('execution context was destroyed', 'PAGE_NAVIGATING'),
        ('cannot find context', 'PAGE_NAVIGATING'),
        ('target page, context or browser has been closed', 'BROWSER_OR_TAB_CLOSED'),
        ('target closed', 'BROWSER_OR_TAB_CLOSED'),
        ('timeout', 'TIMEOUT'),
        ('typeerror', 'JAVASCRIPT_TYPE_ERROR'),
        ('referenceerror', 'JAVASCRIPT_REFERENCE_ERROR'),
        ('syntaxerror', 'JAVASCRIPT_SYNTAX_ERROR'),
        ('frame was detached', 'FRAME_DETACHED'),
        ('not connected', 'BROWSER_DISCONNECTED'),
    )
    return next((label for fragment, label in categories if fragment in message),
                'OTHER_PLAYWRIGHT_ERROR')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--target', type=Decimal, default=Decimal('75'))
    parser.add_argument('--save', action='store_true', help='Save an unencrypted local snapshot (Git ignored).')
    args = parser.parse_args()
    try:
        if not args.target.is_finite():
            raise ValueError('Invalid target')
        target_fraction(args.target)
    except ValueError:
        parser.error('Target must be greater than 0 and at most 100.')
    from playwright.sync_api import sync_playwright, Error
    print('Only continue if local extraction from your own account is permitted.\nNo passwords, cookies or tokens are read or saved by this script.')
    if input('Proceed with local read-only test? [y/N] ').strip().lower() != 'y':
        return
    with sync_playwright() as pw:
        try:
            browser = pw.chromium.launch(headless=False)
        except Error:
            print('Browser could not start. Run: python -m playwright install chromium')
            return
        context = browser.new_context()
        try:
            page = context.new_page()
            try:
                page.goto(PORTAL, wait_until='domcontentloaded', timeout=60000)
            except Error:
                print('Portal did not load automatically. Open the official CUIMS portal in this browser manually.')
            print('In the opened browser, log in normally on the official university site.\nOpen My Attendance, select the desired academic session and wait for the table.\nReturn to this terminal. Enter reads the current page; q quits. To refresh, use the portal normally before pressing Enter again.')
            while True:
                try:
                    command = input('\nPress Enter to capture attendance, or q to quit: ').strip().lower()
                except (EOFError, KeyboardInterrupt):
                    break
                if command == 'q':
                    break
                if command:
                    continue
                stage = 'browser event processing'
                try:
                    # Sync Playwright only processes browser events while its API runs.
                    # Use a currently open tab, not the original tab (which may have closed).
                    open_tabs = [p for p in context.pages if not p.is_closed()]
                    if open_tabs:
                        open_tabs[-1].wait_for_timeout(500)
                    stage = 'attendance page detection'
                    pages = [p for p in context.pages if not p.is_closed() and is_attendance_page(p.url)]
                    print(f'Browser tabs: {len(context.pages)}; attendance tabs: {len(pages)}')
                    if len(pages) != 1:
                        print('Open exactly one official CUIMS My Attendance tab in the test browser.')
                        continue
                    attendance_page = pages[0]
                    stage = 'document readiness'
                    attendance_page.wait_for_load_state('domcontentloaded', timeout=10000)
                    if not is_attendance_page(attendance_page.url):
                        print('The page changed. Reopen My Attendance normally and retry.')
                        continue
                    print('Attendance page recognized.')
                    stage = 'attendance table extraction'
                    rows = extract_tables(attendance_page)
                    print(f'Attendance rows found: {len(rows)}')
                    stage = 'attendance validation'
                    records = normalize_rows(rows, args.target)
                    display(records)
                    if args.save:
                        save_snapshot(records, args.target)
                    print(f'Captured {len(records)} subjects from the currently displayed table.')
                except ValueError as exc:
                    print(f'No snapshot created or updated: {exc}')
                except Error as exc:
                    print(f'Playwright error at: {stage}')
                    print(f'Diagnostic: {describe_browser_error(exc)} ({type(exc).__name__})')
                    print('Check the official attendance page remains open and fully loaded, then retry.')
                    print('You can share these diagnostic lines; raw errors and private URLs are not printed.')
                except OSError:
                    print('Could not save the snapshot. Check local file permissions.')
        finally:
            context.close()
            browser.close()


if __name__ == '__main__':
    main()
