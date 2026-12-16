from decimal import Decimal
import os
import shutil
import pytest
from cuims_live_test import normalize_rows, is_attendance_page, extract_tables, FIELDS


def row(**kwargs):
    d = dict(zip(FIELDS, ['TEST-101','Example Subject','69','45','0','0','10','0','59','45','76.27']))
    d.update(kwargs)
    return d


def test_vdl():
    r=normalize_rows([row()])[0]
    assert r['percentage_matches'] is True
    assert r['calculation']['safe_consecutive_misses']==1
    assert r['calculation']['total']==59


def test_below():
    r=normalize_rows([row(totaldelv='27',totalattd='14',vdl='8',eligibledelivered='19',eligibleattended='14',eligiblepercentage='73.68')])[0]
    assert r['calculation']['classes_needed_to_target']==1


def test_exact():
    r=normalize_rows([row(totaldelv='4',totalattd='3',vdl='0',eligibledelivered='4',eligibleattended='3',eligiblepercentage='75')])[0]
    assert r['calculation']['meets_target'] and r['calculation']['safe_consecutive_misses']==0


def test_zero():
    r=normalize_rows([row(totaldelv='0',totalattd='0',vdl='0',eligibledelivered='0',eligibleattended='0',eligiblepercentage='0')])[0]
    assert r['calculation']['current_percent'] is None and r['percentage_matches'] is None


def test_invalid():
    with pytest.raises(ValueError): normalize_rows([row(eligibleattended='60')])
    with pytest.raises(ValueError): normalize_rows([row(totalattd='ABSENT')])
    with pytest.raises(ValueError): normalize_rows([row(),row()])


def test_mismatch():
    assert normalize_rows([row(eligiblepercentage='50')])[0]['percentage_matches'] is False


def test_origin():
    assert is_attendance_page('https://students.cuchd.in/frmStudentCourseWiseAttendanceSummary.aspx?type=example')
    assert not is_attendance_page('https://students.cuchd.in.evil.example/frmStudentCourseWiseAttendanceSummary.aspx')
    assert not is_attendance_page('http://students.cuchd.in/frmStudentCourseWiseAttendanceSummary.aspx')


def test_dom():
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        path=os.environ.get('CAMPUSOS_TEST_CHROMIUM') or shutil.which('chromium')
        b=p.chromium.launch(headless=True, **({'executable_path': path} if path else {}))
        page=b.new_page()
        headers=['Course Code','Title','Total Delv.','Total Attd.','IDL','ADL','VDL','Medical Leave','Eligible Delivered','Eligible Attended','Eligible Percentage','View Attendance']
        cells=list(row().values())+['VIEW']
        html='<table><tr><td>Unrelated content</td></tr></table><table><tr>'+''.join(f'<th>{v}</th>' for v in headers)+'</tr><tr>'+''.join(f'<td>{v}</td>' for v in cells)+'</tr></table>'
        page.set_content(html)
        assert normalize_rows(extract_tables(page))[0]['course_code']=='TEST-101'
        page.set_content('<table><tr><td>Wrong table</td></tr></table>')
        with pytest.raises(ValueError): extract_tables(page)
        b.close()
