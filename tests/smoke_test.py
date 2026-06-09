#!/usr/bin/env python3
"""End-to-end smoke tests against the running application logic with seeded data."""

import os
import sys

# Use real config with fresh DB
os.environ.pop("FLASK_SKIP_DB_INIT", None)

from ghana_sms.app_factory import create_app
from config import TestConfig


class SmokeConfig(TestConfig):
    TESTING = True
    WTF_CSRF_ENABLED = True
    SEED_DEMO_DATA = True


def run_smoke_tests():
    app = create_app(SmokeConfig)
    client = app.test_client()
    passed = 0
    failed = 0

    def check(name, condition, detail=""):
        nonlocal passed, failed
        if condition:
            print(f"  PASS  {name}")
            passed += 1
        else:
            print(f"  FAIL  {name} {detail}")
            failed += 1

    print("\n=== Ghana SMS Smoke Tests ===\n")

    # Public pages
    r = client.get("/")
    check("Home page loads", r.status_code == 200 and b"Ghana School Management System" in r.data)

    r = client.get("/login")
    check("Login page loads", r.status_code == 200)

    # Dashboard requires auth
    r = client.get("/dashboard", follow_redirects=False)
    check("Dashboard redirects when logged out", r.status_code == 302)

    # Admin login
    r = client.get("/login")
    csrf = r.data.decode().split('name="csrf_token" value="')[1].split('"')[0] if 'csrf_token' in r.data.decode() else ""
    r = client.post("/login", data={"username": "admin", "password": "admin123", "csrf_token": csrf}, follow_redirects=True)
    check("Admin login succeeds", r.status_code == 200 and b"Dashboard" in r.data)

    r = client.get("/students/")
    check("Admin can view students", r.status_code == 200 and b"Students" in r.data)

    r = client.get("/admin/audit")
    check("Admin can view audit log", r.status_code == 200 and b"Audit Log" in r.data)

    r = client.get("/fees/")
    check("Admin can view fees", r.status_code == 200)

    r = client.get("/reports/")
    check("Admin can view reports", r.status_code == 200)

    client.get("/logout")

    # Teacher login (kwame assigned JHS 1 A)
    r = client.get("/login")
    csrf = r.data.decode().split('name="csrf_token" value="')[1].split('"')[0]
    client.post("/login", data={"username": "kwame", "password": "teacher123", "csrf_token": csrf}, follow_redirects=True)

    r = client.get("/attendance/?class_level=JHS+1&stream=A")
    check("Teacher can access assigned class attendance", r.status_code == 200)

    r = client.get("/attendance/?class_level=JHS+1&stream=B", follow_redirects=False)
    check("Teacher blocked from unassigned class", r.status_code == 403)

    client.get("/logout")

    # Parent login (linked to 2 children)
    r = client.get("/login")
    csrf = r.data.decode().split('name="csrf_token" value="')[1].split('"')[0]
    client.post("/login", data={"username": "parent", "password": "parent123", "csrf_token": csrf}, follow_redirects=True)

    r = client.get("/dashboard")
    check("Parent dashboard loads", r.status_code == 200 and b"My Children" in r.data)

    r = client.get("/students/")
    check("Parent can list linked children", r.status_code == 200)

    r = client.get("/fees/balances", follow_redirects=False)
    check("Parent blocked from fee balances", r.status_code == 302)

    client.get("/logout")

    # Accountant login
    r = client.get("/login")
    csrf = r.data.decode().split('name="csrf_token" value="')[1].split('"')[0]
    client.post("/login", data={"username": "accountant", "password": "accountant123", "csrf_token": csrf}, follow_redirects=True)

    r = client.get("/fees/")
    check("Accountant can view fees", r.status_code == 200)

    r = client.get("/fees/balances")
    check("Accountant can view fee balances", r.status_code == 200)

    print(f"\n=== Results: {passed} passed, {failed} failed ===\n")
    return failed == 0


if __name__ == "__main__":
    ok = run_smoke_tests()
    sys.exit(0 if ok else 1)
