from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db import Base, get_db
from app import models  # noqa: F401
from app.main import app


@pytest.fixture()
def client() -> Generator[TestClient, None, None]:
    engine = create_engine(
        "sqlite+pysqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


def register(client: TestClient, organization: str, email: str) -> tuple[str, str]:
    response = client.post("/api/v1/auth/register", json={
        "organization_name": organization,
        "full_name": "CRM Admin",
        "email": email,
        "password": "long-test-password-2026",
    })
    assert response.status_code == 201, response.text
    data = response.json()
    return data["access_token"], data["organization_id"]


def auth(token: str) -> dict[str, str]:
    return {"Authorization": "Bearer " + token}


def test_workspace_crm_flow_and_tenant_isolation(client: TestClient):
    token_a, _ = register(client, "Alpha Workspace", "alpha@example.com")
    token_b, _ = register(client, "Beta Workspace", "beta@example.com")

    company_response = client.post(
        "/api/v1/companies",
        headers=auth(token_a),
        json={"name": "Northstar Systems", "industry": "Software", "domain": "northstar.example"},
    )
    assert company_response.status_code == 201, company_response.text
    company_id = company_response.json()["id"]
    company_update = client.patch(
        "/api/v1/companies/" + company_id,
        headers=auth(token_a),
        json={"phone": "+91 90000 10000"},
    )
    assert company_update.status_code == 200, company_update.text

    contact_response = client.post(
        "/api/v1/contacts",
        headers=auth(token_a),
        json={
            "name": "Aarav Mehta",
            "email": "aarav@example.com",
            "company_id": company_id,
            "status": "Qualified",
            "lead_source": "referral",
        },
    )
    assert contact_response.status_code == 201, contact_response.text
    contact = contact_response.json()
    assert contact["lead_score"] > 0
    contact_update = client.patch(
        "/api/v1/contacts/" + contact["id"],
        headers=auth(token_a),
        json={"job_title": "Sales Director"},
    )
    assert contact_update.status_code == 200, contact_update.text
    assert contact_update.json()["job_title"] == "Sales Director"

    activity_response = client.post(
        "/api/v1/activities",
        headers=auth(token_a),
        json={"contact_id": contact["id"], "kind": "call", "subject": "Discovery call"},
    )
    assert activity_response.status_code == 201, activity_response.text
    refreshed_contact = client.get("/api/v1/contacts", headers=auth(token_a)).json()[0]
    assert refreshed_contact["lead_score"] > contact["lead_score"]
    timeline = client.get(
        "/api/v1/contacts/" + contact["id"] + "/timeline",
        headers=auth(token_a),
    )
    assert timeline.status_code == 200
    assert any(event["subject"] == "Discovery call" for event in timeline.json())

    deal_response = client.post(
        "/api/v1/deals",
        headers=auth(token_a),
        json={
            "name": "Annual subscription",
            "company_id": company_id,
            "contact_id": contact["id"],
            "amount": "10000.00",
            "stage": "Proposal",
        },
    )
    assert deal_response.status_code == 201, deal_response.text
    deal_id = deal_response.json()["id"]

    stage_response = client.patch(
        "/api/v1/deals/" + deal_id,
        headers=auth(token_a),
        json={"stage": "Won"},
    )
    assert stage_response.status_code == 200, stage_response.text
    assert stage_response.json()["probability"] == 100

    task_response = client.post(
        "/api/v1/tasks",
        headers=auth(token_a),
        json={"title": "Send onboarding plan", "contact_id": contact["id"]},
    )
    assert task_response.status_code == 201, task_response.text

    financial = client.get("/api/v1/analytics/financial", headers=auth(token_a))
    assert financial.status_code == 200
    assert financial.json()["won_revenue"] == "10000.00"

    # Beta must not see Alpha's rows or attach Alpha's company to a Beta contact.
    assert client.get("/api/v1/contacts", headers=auth(token_b)).json() == []
    cross_tenant = client.post(
        "/api/v1/contacts",
        headers=auth(token_b),
        json={"name": "Out of tenant", "company_id": company_id},
    )
    assert cross_tenant.status_code == 404


def test_viewer_is_read_only_and_admin_can_add_existing_user(client: TestClient):
    admin_token, admin_org_id = register(client, "Workspace One", "admin@example.com")
    register(client, "Workspace Two", "viewer@example.com")

    add_response = client.post(
        "/api/v1/team/members",
        headers=auth(admin_token),
        json={"email": "viewer@example.com", "role": "viewer"},
    )
    assert add_response.status_code == 201, add_response.text

    viewer_login = client.post("/api/v1/auth/login", json={
        "email": "viewer@example.com",
        "password": "long-test-password-2026",
        "organization_id": admin_org_id,
    })
    assert viewer_login.status_code == 200, viewer_login.text
    viewer_workspace_token = viewer_login.json()["access_token"]

    read_response = client.get("/api/v1/companies", headers=auth(viewer_workspace_token))
    assert read_response.status_code == 200

    write_response = client.post(
        "/api/v1/companies",
        headers=auth(viewer_workspace_token),
        json={"name": "Should Be Blocked"},
    )
    assert write_response.status_code == 403


def test_server_serves_authenticated_workspace_shell(client: TestClient):
    response = client.get("/")
    assert response.status_code == 200
    assert "LeadFlow CRM" in response.text
    assert "authForm" in response.text
    assert response.headers["x-frame-options"] == "DENY"
    script = client.get("/app.js")
    assert script.status_code == 200
    assert "leadflow_access_token" in script.text

def test_archive_and_audit_lifecycle(client: TestClient):
    token, _ = register(client, "Audit Workspace", "audit-admin@example.com")
    company = client.post(
        "/api/v1/companies",
        headers=auth(token),
        json={"name": "Archive Candidate"},
    )
    assert company.status_code == 201, company.text
    company_id = company.json()["id"]

    archive = client.delete("/api/v1/companies/" + company_id, headers=auth(token))
    assert archive.status_code == 204
    assert client.get("/api/v1/companies", headers=auth(token)).json() == []
    archived = client.get(
        "/api/v1/companies?include_archived=true",
        headers=auth(token),
    )
    assert archived.status_code == 200
    assert archived.json()[0]["archived_at"] is not None

    events = client.get("/api/v1/audit/events", headers=auth(token))
    assert events.status_code == 200
    assert any(
        item["action"] == "created" and item["entity_type"] == "company"
        for item in events.json()
    )
    assert any(
        item["action"] == "archived" and item["entity_type"] == "company"
        for item in events.json()
    )


def test_task_update_reopen_archive_and_role_guard(client: TestClient):
    admin_token, org_id = register(client, "Task Workspace", "task-admin@example.com")
    task = client.post(
        "/api/v1/tasks",
        headers=auth(admin_token),
        json={"title": "Prepare customer proposal"},
    )
    assert task.status_code == 201, task.text
    task_id = task.json()["id"]

    completed = client.patch(
        "/api/v1/tasks/" + task_id,
        headers=auth(admin_token),
        json={"completed": True, "title": "Prepare final customer proposal"},
    )
    assert completed.status_code == 200
    assert completed.json()["completed_at"] is not None

    reopened = client.patch(
        "/api/v1/tasks/" + task_id,
        headers=auth(admin_token),
        json={"completed": False},
    )
    assert reopened.status_code == 200
    assert reopened.json()["completed_at"] is None

    viewer_token, _ = register(client, "Viewer Task Workspace", "task-viewer@example.com")
    add_viewer = client.post(
        "/api/v1/team/members",
        headers=auth(admin_token),
        json={"email": "task-viewer@example.com", "role": "viewer"},
    )
    assert add_viewer.status_code == 201
    viewer_access = client.post("/api/v1/auth/login", json={
        "email": "task-viewer@example.com",
        "password": "long-test-password-2026",
        "organization_id": org_id,
    })
    assert viewer_access.status_code == 200
    viewer_workspace_token = viewer_access.json()["access_token"]

    blocked = client.patch(
        "/api/v1/tasks/" + task_id,
        headers=auth(viewer_workspace_token),
        json={"title": "Unauthorized edit"},
    )
    assert blocked.status_code == 403

    archive = client.delete("/api/v1/tasks/" + task_id, headers=auth(admin_token))
    assert archive.status_code == 204
    assert client.get("/api/v1/tasks?include_completed=true", headers=auth(admin_token)).json() == []
