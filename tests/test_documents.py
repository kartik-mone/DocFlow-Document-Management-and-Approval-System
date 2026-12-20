def emailed(sent_emails, to, subject):
    """True if an email with this subject was sent to this address."""
    return any(t == to and s == subject for t, s, _ in sent_emails)


def test_upload_creates_draft(client, make_user, upload):
    rahul = make_user("rahul")
    r = upload(rahul)
    assert r.status_code == 201
    assert r.json()["status"] == "DRAFT"
    assert r.json()["version"] == 1
    assert "file_path" not in r.json()          # server path stays private


def test_upload_rejects_bad_file_type(client, make_user, upload):
    rahul = make_user("rahul")
    assert upload(rahul, filename="virus.exe").status_code == 400


def test_full_approval_workflow(client, make_user, upload, sent_emails):
    rahul = make_user("rahul")
    manager = make_user("meena", "manager")

    # 1. Rahul uploads and submits
    doc_id = upload(rahul).json()["id"]
    r = client.post(f"/documents/{doc_id}/submit", headers=rahul["headers"])
    assert r.json()["status"] == "PENDING"
    assert emailed(sent_emails, manager["email"], "Approval needed")

    # 2. The manager sees it and rejects it with a reason
    pending = client.get("/documents/pending", headers=manager["headers"]).json()
    assert [d["id"] for d in pending] == [doc_id]
    r = client.post(f"/documents/{doc_id}/reject", headers=manager["headers"],
                    json={"message": "Signature is missing."})
    assert r.json()["status"] == "REJECTED"
    assert emailed(sent_emails, rahul["email"], "Document REJECTED")

    # 3. Rahul sees the status and the reason
    mine = client.get("/documents", headers=rahul["headers"]).json()[0]
    assert mine["status"] == "REJECTED"
    assert mine["reject_reason"] == "Signature is missing."

    # 4. Rahul re-uploads: back to DRAFT, version 2, reason cleared
    r = client.put(f"/documents/{doc_id}/reupload", headers=rahul["headers"],
                   files={"file": ("fixed.pdf", b"%PDF-1.4 fixed", "application/pdf")})
    assert r.status_code == 200
    assert r.json()["status"] == "DRAFT"
    assert r.json()["version"] == 2
    assert r.json()["reject_reason"] is None

    # 5. Submit again and the manager approves
    client.post(f"/documents/{doc_id}/submit", headers=rahul["headers"])
    r = client.post(f"/documents/{doc_id}/approve", headers=manager["headers"])
    assert r.status_code == 200
    assert r.json()["status"] == "APPROVED"
    assert emailed(sent_emails, rahul["email"], "Document APPROVED")


def test_employee_cannot_approve(client, make_user, upload):
    rahul = make_user("rahul")
    doc_id = upload(rahul).json()["id"]
    client.post(f"/documents/{doc_id}/submit", headers=rahul["headers"])
    assert client.post(f"/documents/{doc_id}/approve", headers=rahul["headers"]).status_code == 403


def test_employee_cannot_see_pending_list(client, make_user):
    rahul = make_user("rahul")
    assert client.get("/documents/pending", headers=rahul["headers"]).status_code == 403


def test_cannot_submit_twice(client, make_user, upload):
    rahul = make_user("rahul")
    doc_id = upload(rahul).json()["id"]
    assert client.post(f"/documents/{doc_id}/submit", headers=rahul["headers"]).status_code == 200
    assert client.post(f"/documents/{doc_id}/submit", headers=rahul["headers"]).status_code == 400


def test_cannot_reupload_unless_rejected(client, make_user, upload):
    rahul = make_user("rahul")
    doc_id = upload(rahul).json()["id"]
    r = client.put(f"/documents/{doc_id}/reupload", headers=rahul["headers"],
                   files={"file": ("x.pdf", b"%PDF-1.4 x", "application/pdf")})
    assert r.status_code == 400


def test_cannot_decide_a_draft(client, make_user, upload):
    rahul = make_user("rahul")
    manager = make_user("meena", "manager")
    doc_id = upload(rahul).json()["id"]
    # A manager cannot even see someone else's DRAFT, so this is a 404
    assert client.post(f"/documents/{doc_id}/approve", headers=manager["headers"]).status_code == 404


def test_cannot_approve_twice(client, make_user, upload):
    rahul = make_user("rahul")
    manager = make_user("meena", "manager")
    doc_id = upload(rahul).json()["id"]
    client.post(f"/documents/{doc_id}/submit", headers=rahul["headers"])
    assert client.post(f"/documents/{doc_id}/approve", headers=manager["headers"]).status_code == 200
    assert client.post(f"/documents/{doc_id}/approve", headers=manager["headers"]).status_code == 400


def test_manager_cannot_approve_own_document(client, make_user, upload):
    manager = make_user("meena", "manager")
    doc_id = upload(manager).json()["id"]
    client.post(f"/documents/{doc_id}/submit", headers=manager["headers"])
    assert client.post(f"/documents/{doc_id}/approve", headers=manager["headers"]).status_code == 403


def test_reject_message_must_be_5_to_200_characters(client, make_user, upload):
    rahul = make_user("rahul")
    manager = make_user("meena", "manager")
    doc_id = upload(rahul).json()["id"]
    client.post(f"/documents/{doc_id}/submit", headers=rahul["headers"])
    for bad in ("no", "x" * 201):
        r = client.post(f"/documents/{doc_id}/reject", json={"message": bad}, headers=manager["headers"])
        assert r.status_code == 422


def test_other_employee_cannot_download(client, make_user, upload):
    rahul = make_user("rahul")
    other = make_user("sneha")
    doc_id = upload(rahul).json()["id"]
    assert client.get(f"/documents/{doc_id}/download", headers=other["headers"]).status_code == 404


def test_owner_can_download(client, make_user, upload):
    rahul = make_user("rahul")
    doc_id = upload(rahul).json()["id"]
    r = client.get(f"/documents/{doc_id}/download", headers=rahul["headers"])
    assert r.status_code == 200
    assert r.content == b"%PDF-1.4 fake content"