"""Backend API tests for Placement Management System (Django + DRF).

Session-based auth: login via /login/ (CSRF form POST) then use session cookies
for API calls. Non-GET API calls need X-CSRFToken header.
"""

import os
import re
import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")
USERNAME = "admin"
PASSWORD = "admin123"


def _csrf(session, url):
    session.get(url, timeout=15)
    return session.cookies.get("csrftoken")


@pytest.fixture(scope="session")
def anon_client():
    s = requests.Session()
    s.headers.update({"Accept": "application/json"})
    return s


@pytest.fixture(scope="session")
def auth_client():
    s = requests.Session()
    login_url = f"{BASE_URL}/login/"
    token = _csrf(s, login_url)
    assert token, "No csrftoken cookie set on /login/"
    r = s.post(
        login_url,
        data={"username": USERNAME, "password": PASSWORD, "csrfmiddlewaretoken": token},
        headers={"Referer": login_url},
        allow_redirects=False,
        timeout=15,
    )
    assert r.status_code in (302, 303), f"Login failed: {r.status_code} {r.text[:200]}"
    # After login, csrftoken may rotate
    s.headers.update({"Accept": "application/json"})
    return s


# ------------ AUTH TESTS ------------
class TestAuth:
    def test_login_page_loads(self, anon_client):
        r = anon_client.get(f"{BASE_URL}/login/", timeout=15)
        assert r.status_code == 200
        assert "csrfmiddlewaretoken" in r.text

    def test_api_requires_auth(self, anon_client):
        r = anon_client.get(f"{BASE_URL}/api/students/", timeout=15)
        assert r.status_code in (401, 403)

    def test_protected_page_redirects(self, anon_client):
        r = anon_client.get(f"{BASE_URL}/students/", allow_redirects=False, timeout=15)
        assert r.status_code in (301, 302)
        assert "/login" in r.headers.get("Location", "")

    def test_login_wrong_credentials(self):
        s = requests.Session()
        token = _csrf(s, f"{BASE_URL}/login/")
        r = s.post(
            f"{BASE_URL}/login/",
            data={"username": "admin", "password": "wrong", "csrfmiddlewaretoken": token},
            headers={"Referer": f"{BASE_URL}/login/"},
            allow_redirects=False,
            timeout=15,
        )
        # Django renders 200 with error message on invalid login
        assert r.status_code == 200
        assert re.search(r"invalid|correct|error", r.text, re.I)

    def test_login_success(self, auth_client):
        # Confirm authed request works
        r = auth_client.get(f"{BASE_URL}/api/students/", timeout=15)
        assert r.status_code == 200


# ------------ LIST ENDPOINTS ------------
class TestListEndpoints:
    ENDPOINTS = [
        "/api/students/",
        "/api/companies/",
        "/api/applications/",
        "/api/placements/",
        "/api/student-rounds/",
        "/api/interview-rounds/",
    ]

    @pytest.mark.parametrize("path", ENDPOINTS)
    def test_list_ok(self, auth_client, path):
        r = auth_client.get(f"{BASE_URL}{path}", timeout=20)
        assert r.status_code == 200, f"{path} => {r.status_code} {r.text[:200]}"
        data = r.json()
        assert isinstance(data, (list, dict))

    def test_seed_data_present(self, auth_client):
        r = auth_client.get(f"{BASE_URL}/api/students/", timeout=20)
        data = r.json()
        items = data if isinstance(data, list) else data.get("results", [])
        assert len(items) > 0, "No seeded students"
        s0 = items[0]
        for f in ("roll_no", "name", "department"):
            assert f in s0, f"Missing field {f} in student"


# ------------ ANALYTICS ------------
class TestAnalytics:
    ENDPOINTS = [
        "/api/analytics/dashboard/",
        "/api/analytics/departments/",
        "/api/analytics/companies/",
        "/api/analytics/rounds/",
        "/api/analytics/salary/",
        "/api/analytics/category-placement/",
        "/api/analytics/intellect-placement/",
        "/api/analytics/monthly-placement/",
    ]

    @pytest.mark.parametrize("path", ENDPOINTS)
    def test_analytics_ok(self, auth_client, path):
        r = auth_client.get(f"{BASE_URL}{path}", timeout=25)
        assert r.status_code == 200, f"{path} => {r.status_code} {r.text[:200]}"
        r.json()

    def test_dashboard_stats_shape(self, auth_client):
        r = auth_client.get(f"{BASE_URL}/api/analytics/dashboard/", timeout=25)
        data = r.json()
        assert "stats" in data
        stats = data["stats"]
        for key in ("total_students", "total_companies", "total_applications"):
            assert key in stats, f"Missing {key}: keys={list(stats.keys())}"


# ------------ CRUD (Student) ------------
class TestStudentCRUD:
    created_id = None

    def _csrf_header(self, client):
        # Ensure we have csrftoken cookie for POST
        if not client.cookies.get("csrftoken"):
            client.get(f"{BASE_URL}/", timeout=15)
        return {
            "X-CSRFToken": client.cookies.get("csrftoken"),
            "Referer": f"{BASE_URL}/",
            "Content-Type": "application/json",
        }

    def test_create_student(self, auth_client):
        headers = self._csrf_header(auth_client)
        payload = {
            "roll_no": "TEST_R001",
            "name": "TEST_Student",
            "department": "CSE",
            "specialization": "AI",
            "passout_year": 2026,
            "gender": "Male",
            "category": "Outstanding",
            "intellect": "Coding",
            "email": "test_student@example.com",
            "phone": "9999999999",
            "original_marksheet_received": False,
        }
        r = auth_client.post(
            f"{BASE_URL}/api/students/",
            json=payload,
            headers=headers,
            timeout=20,
        )
        assert r.status_code in (200, 201), f"Create failed: {r.status_code} {r.text[:300]}"
        data = r.json()
        assert data["roll_no"] == "TEST_R001"
        assert data["name"] == "TEST_Student"
        assert "id" in data
        TestStudentCRUD.created_id = data["id"]

    def test_get_created_student(self, auth_client):
        sid = TestStudentCRUD.created_id
        assert sid, "Prior create failed"
        r = auth_client.get(f"{BASE_URL}/api/students/{sid}/", timeout=15)
        assert r.status_code == 200
        data = r.json()
        assert data["roll_no"] == "TEST_R001"
        assert data["department"] == "CSE"

    def test_update_student(self, auth_client):
        sid = TestStudentCRUD.created_id
        assert sid
        headers = self._csrf_header(auth_client)
        r = auth_client.patch(
            f"{BASE_URL}/api/students/{sid}/",
            json={"name": "TEST_Student_Updated"},
            headers=headers,
            timeout=20,
        )
        assert r.status_code == 200, f"{r.status_code} {r.text[:200]}"
        assert r.json()["name"] == "TEST_Student_Updated"

        # Verify persisted
        r2 = auth_client.get(f"{BASE_URL}/api/students/{sid}/", timeout=15)
        assert r2.json()["name"] == "TEST_Student_Updated"

    def test_delete_student(self, auth_client):
        sid = TestStudentCRUD.created_id
        assert sid
        headers = self._csrf_header(auth_client)
        r = auth_client.delete(
            f"{BASE_URL}/api/students/{sid}/", headers=headers, timeout=15
        )
        assert r.status_code in (200, 204)
        r2 = auth_client.get(f"{BASE_URL}/api/students/{sid}/", timeout=15)
        assert r2.status_code == 404


# ------------ Template pages load ------------
class TestPagesLoad:
    PAGES = ["/", "/students/", "/companies/", "/applications/",
             "/placements/", "/analytics/", "/reports/", "/interviews/"]

    @pytest.mark.parametrize("path", PAGES)
    def test_page_authenticated(self, auth_client, path):
        r = auth_client.get(f"{BASE_URL}{path}", timeout=20)
        assert r.status_code == 200, f"{path} => {r.status_code}"
        assert "<html" in r.text.lower()

    def test_student_import_template(self, auth_client):
        r = auth_client.get(f"{BASE_URL}/students/import-template/", timeout=20)
        assert r.status_code == 200
        ct = r.headers.get("Content-Type", "")
        assert "spreadsheet" in ct or "xlsx" in ct or "octet-stream" in ct, f"Unexpected content-type: {ct}"
        assert len(r.content) > 100
        # xlsx files start with PK zip signature
        assert r.content[:2] == b"PK", "Not a valid xlsx file"

    def test_companies_api_regression(self, auth_client):
        """Regression: /api/companies/ previously 500 due to annotation/@property clash."""
        r = auth_client.get(f"{BASE_URL}/api/companies/", timeout=20)
        assert r.status_code == 200, f"/api/companies/ => {r.status_code} {r.text[:300]}"
        data = r.json()
        items = data if isinstance(data, list) else data.get("results", [])
        assert len(items) > 0
        c0 = items[0]
        for f in ("applicant_count", "selected_count", "rounds"):
            assert f in c0, f"Missing {f} in company response: keys={list(c0.keys())}"

    def test_student_export_csv(self, auth_client):
        r = auth_client.get(f"{BASE_URL}/students/export/?format=csv", timeout=30)
        assert r.status_code == 200, r.text[:200]
        assert len(r.content) > 0
        assert "text/csv" in r.headers.get("Content-Type", "")

    def test_student_export_xlsx(self, auth_client):
        r = auth_client.get(f"{BASE_URL}/students/export/?format=xlsx", timeout=30)
        assert r.status_code == 200, r.text[:200]
        assert r.content[:2] == b"PK", "Not a valid xlsx (missing PK zip signature)"
        assert len(r.content) > 500


# ------------ Report exports (bug fix verification) ------------
REPORT_TYPES_FOR_EXPORT = [
    "student_master",
    "placed",
    "unplaced",
    "salary",
    "company_placement",
    "department_placement",
    "interview_round",
    "application",
    "category_placement",
    "intellect_placement",
]


class TestReportExports:
    @pytest.mark.parametrize("rtype", REPORT_TYPES_FOR_EXPORT)
    def test_report_export_xlsx(self, auth_client, rtype):
        r = auth_client.get(
            f"{BASE_URL}/reports/{rtype}/export/?format=xlsx", timeout=30
        )
        assert r.status_code == 200, f"{rtype} xlsx => {r.status_code} {r.text[:200]}"
        assert r.content[:2] == b"PK", f"{rtype} xlsx not a valid zip/xlsx"
        assert len(r.content) > 500

    @pytest.mark.parametrize("rtype", REPORT_TYPES_FOR_EXPORT)
    def test_report_export_csv(self, auth_client, rtype):
        r = auth_client.get(
            f"{BASE_URL}/reports/{rtype}/export/?format=csv", timeout=30
        )
        assert r.status_code == 200, f"{rtype} csv => {r.status_code} {r.text[:200]}"
        assert "text/csv" in r.headers.get("Content-Type", "")
        assert len(r.content) > 0

    def test_unknown_report_redirects(self, auth_client):
        r = auth_client.get(
            f"{BASE_URL}/reports/nonexistent/export/?format=csv",
            timeout=15,
            allow_redirects=False,
        )
        assert r.status_code in (301, 302)
