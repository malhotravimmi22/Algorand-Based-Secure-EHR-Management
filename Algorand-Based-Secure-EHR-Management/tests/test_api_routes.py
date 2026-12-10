"""API tests use synthetic data only and do not contact external services."""
from backend.app import app


def test_health_endpoint_is_liveness_only():
    response = app.test_client().get("/health")
    assert response.status_code == 200
    payload = response.get_json()
    assert payload["status"] == "ok"
    assert payload["external_services_checked"] is False


def test_patient_registration_login_and_session():
    client = app.test_client()
    email = "patient-test-2026@example.invalid"
    password = "Synthetic-Research-Passphrase-2026"

    registered = client.post("/patients/register", json={
        "email": email,
        "password": password,
        "display_name": "Synthetic Test Patient",
    })
    assert registered.status_code == 201
    patient_id = registered.get_json()["patient"]["patient_id"]

    logged_in = client.post("/patients/login", json={
        "email": email,
        "password": password,
    })
    assert logged_in.status_code == 200
    token = logged_in.get_json()["authentication"]["access_token"]

    session = client.get("/patients/session", headers={
        "Authorization": f"Bearer {token}",
    })
    assert session.status_code == 200
    assert session.get_json()["patient_id"] == patient_id

    logged_out = client.post("/patients/logout", headers={
        "Authorization": f"Bearer {token}",
    })
    assert logged_out.status_code == 200

    expired = client.get("/patients/session", headers={
        "Authorization": f"Bearer {token}",
    })
    assert expired.status_code == 401


def test_hospital_registration_is_pending_until_external_verification():
    client = app.test_client()
    registered = client.post("/hospitals/register", json={
        "hospital_name": "Synthetic Research Hospital",
        "registration_number": "SYNTH-HOSP-TEST-2026",
        "email": "hospital-test-2026@example.invalid",
        "password": "Synthetic-Hospital-Passphrase-2026",
    })
    assert registered.status_code == 201
    assert registered.get_json()["hospital"]["verification_status"] == "pending"

    login = client.post("/hospitals/login", json={
        "email": "hospital-test-2026@example.invalid",
        "password": "Synthetic-Hospital-Passphrase-2026",
    })
    assert login.status_code == 401


def test_legacy_ehr_routes_are_disabled():
    client = app.test_client()
    upload = client.post("/ehr/upload")
    verify = client.post("/ehr/verify", json={"cid": "fake", "sha256": "00"})
    assert upload.status_code == 410
    assert verify.status_code == 410


def test_secure_ehr_routes_require_authenticated_sessions():
    client = app.test_client()
    upload = client.post("/ehr/records")
    retrieve = client.get("/ehr/records/00000000-0000-0000-0000-000000000000")
    assert upload.status_code == 401
    assert retrieve.status_code == 401


def test_wallet_binding_requires_an_authenticated_account():
    client = app.test_client()
    challenge = client.post("/wallet/challenge", json={"address": "invalid"})
    verify = client.post("/wallet/verify", json={
        "nonce": "not-a-real-nonce", "signature_base64": "eA==",
    })
    assert challenge.status_code == 401
    assert verify.status_code == 401


def test_patient_consent_submission_requires_patient_session():
    client = app.test_client()
    response = client.post("/consent/transactions", json={
        "operation": "grant",
        "hospital_id": "HOSP-TEST-001",
        "signed_transaction_base64": "ZmFrZQ==",
    })
    assert response.status_code == 401
