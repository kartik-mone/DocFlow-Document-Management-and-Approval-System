from conftest import PASSWORD


def signup(client, email="rahul@test.com", password=PASSWORD, confirm=PASSWORD):
    return client.post("/auth/signup", json={
        "first_name": "Rahul", "last_name": "Patil", "email": email,
        "password": password, "confirm_password": confirm})


def test_signup_generates_employee_id(client):
    r = signup(client)
    assert r.status_code == 201
    assert r.json()["employee_id"] == "EMP0001"


def test_signup_duplicate_email_is_rejected(client):
    signup(client)
    assert signup(client).status_code == 409


def test_signup_password_mismatch(client):
    assert signup(client, confirm="Different@1").status_code == 422


def test_signup_short_password(client):
    assert signup(client, password="short", confirm="short").status_code == 422


def test_login_with_email_and_with_employee_id(client):
    signup(client)
    by_email = client.post("/auth/login", json={"identifier": "rahul@test.com", "password": PASSWORD})
    by_id = client.post("/auth/login", json={"identifier": "EMP0001", "password": PASSWORD})
    assert by_email.status_code == 200 and "access_token" in by_email.json()
    assert by_id.status_code == 200


def test_login_wrong_password(client):
    signup(client)
    r = client.post("/auth/login", json={"identifier": "rahul@test.com", "password": "Wrong@1234"})
    assert r.status_code == 401


def test_protected_api_needs_a_token(client):
    # Some FastAPI versions answer 401, others 403, when the header is missing
    assert client.get("/documents").status_code in (401, 403)


def test_garbage_token_is_rejected(client):
    r = client.get("/documents", headers={"Authorization": "Bearer not-a-real-token"})
    assert r.status_code == 401


def test_deactivated_user_is_blocked(client, make_user):
    admin = make_user("admin", "admin")
    rahul = make_user("rahul")
    r = client.patch(f"/admin/users/{rahul['employee_id']}",
                     json={"role": "employee", "is_active": False}, headers=admin["headers"])
    assert r.status_code == 200
    # Rahul's token is still valid, but the account is now inactive
    assert client.get("/documents", headers=rahul["headers"]).status_code == 401