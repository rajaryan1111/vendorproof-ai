"""Workspace projections use the latest recorded verification and human decisions."""


def test_worklist_is_searchable_attributed_and_tenant_scoped(accounts):
    admin = accounts["admin"]
    outside = accounts["outside"]
    root = "/api/v1/suppliers"
    first = admin.post(root, json={"name": "Alpha"}).json()["id"]
    sid = admin.post(root, json={"name": "Zinc"}).json()["id"]
    assert outside.post(root, json={"name": "Zinc"}).status_code == 201
    view = root + "/" + sid
    assert admin.get(root + "?q=" + sid[:10]).json()[0]["id"] == sid
    blank = admin.get(view + "?workspace=true").json()
    assert blank["verification_status"] == "not_evaluated"
    assert blank["missing_documents"] is None
    assert [x["action"] for x in blank["history"]] == ["Created supplier"]

    policy = view + "/verification/policy"
    runs = view + "/verification/runs"
    assert admin.put(
        policy + "?previous=0", json={"rules": [{"category": "tax"}]}
    ).is_success
    first_run = admin.post(runs).json()["id"]
    assert admin.put(
        policy + "?previous=1", json={"rules": [{"category": "bank"}]}
    ).is_success
    current_run = admin.post(runs).json()["id"]
    assert current_run != first_run
    rows = admin.get(root + "?verification=needs_review&sort=issues").json()
    assert [row["id"] for row in rows] == [sid]
    assert rows[0]["missing_documents"] == ["bank"]
    assert rows[0]["pending_issues"] == 2
    assert [row["id"] for row in admin.get(root + "?sort=issues").json()] == [
        sid,
        first,
    ]
    assert admin.get(root + "?sort=unknown").status_code == 422
    dash = admin.get("/api/v1/dashboard").json()
    assert dash["verification_pending"] == 2
    assert all(item["run_id"] == current_run for item in dash["work_queue"])
    assert len(dash["work_queue"]) == 2
    current = admin.get(view + "?workspace=true").json()
    assert len(current["exceptions"]) == 2
    for issue in current["exceptions"]:
        response = admin.post(
            view + "/verification/findings/" + issue["id"] + "/review",
            json={
                "previous": 0,
                "status": "dismissed",
                "reason": "Reviewed the synthetic case.",
            },
        )
        assert response.is_success
    completed = admin.get(root + "?verification=no_open_issues").json()
    assert [row["id"] for row in completed] == [sid]
    assert completed[0]["missing_documents"] == ["bank"]  # Frozen checklist.
    assert admin.get("/api/v1/dashboard").json()["work_queue"] == []
    history = admin.get(view + "?workspace=true").json()["history"]
    assert history[0]["reason"] == "Reviewed the synthetic case."
    assert (
        history[0]["actor"]
        and history[0]["finding_id"]
        and history[0]["status"] == "dismissed"
    )
    restricted = accounts["auditor"].get(view + "?workspace=true").json()
    assert all("reason" not in item for item in restricted["history"])
    assert all("actor" in item for item in restricted["history"])
    assert outside.get(view + "?workspace=true").status_code == 404
    assert outside.get(root + "?q=" + sid).json() == []
    assert outside.get("/api/v1/dashboard").json()["work_queue"] == []
    assert admin.delete(view).is_success
    assert (
        len(admin.get(root + "?archived=true&verification=no_open_issues").json()) == 1
    )
