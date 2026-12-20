def test_dashboard_counts(client, make_user, upload):
    admin = make_user("admin", "admin")
    rahul = make_user("rahul")
    upload(rahul)
    r = client.get("/admin/dashboard", headers=admin["headers"])
    assert r.status_code == 200
    assert r.json() == {"total_users": 2, "total_documents": 1,
                        "pending": 0, "approved": 0, "rejected": 0}


def test_employee_cannot_open_admin_apis(client, make_user):
    rahul = make_user("rahul")
    assert client.get("/admin/dashboard", headers=rahul["headers"]).status_code == 403
    assert client.get("/admin/activity", headers=rahul["headers"]).status_code == 403


def test_admin_can_make_a_manager(client, make_user):
    admin = make_user("admin", "admin")
    rahul = make_user("rahul")
    # Before: Rahul is an employee
    assert client.get("/documents/pending", headers=rahul["headers"]).status_code == 403
    r = client.patch(f"/admin/users/{rahul['employee_id']}",
                     json={"role": "manager", "is_active": True}, headers=admin["headers"])
    assert r.status_code == 200
    assert r.json() == {"message": "User updated"}
    # After: the same token now has manager rights, because the role is read from the database
    assert client.get("/documents/pending", headers=rahul["headers"]).status_code == 200


def test_invalid_role_is_rejected(client, make_user):
    admin = make_user("admin", "admin")
    rahul = make_user("rahul")
    r = client.patch(f"/admin/users/{rahul['employee_id']}",
                     json={"role": "superuser"}, headers=admin["headers"])
    assert r.status_code == 422


def test_unknown_user_returns_404(client, make_user):
    admin = make_user("admin", "admin")
    r = client.patch("/admin/users/EMP9999", json={"role": "manager"}, headers=admin["headers"])
    assert r.status_code == 404


def test_activity_report_records_actions(client, make_user, upload):
    admin = make_user("admin", "admin")
    rahul = make_user("rahul")
    upload(rahul)
    r = client.get("/admin/activity", headers=admin["headers"])
    assert r.status_code == 200
    actions = {entry["action"] for entry in r.json()}
    assert {"SIGNUP", "LOGIN", "UPLOAD"} <= actions