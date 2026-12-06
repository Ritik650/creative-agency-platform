"""Background job queue, scheduled scans and the cron trigger endpoint."""

from datetime import date, timedelta

from sqlalchemy import text

from app.jobs import queue
from app.jobs.handlers import scan_milestone_deadlines, scan_pending_timesheets, scan_team_overload
from app.jobs.runner import enqueue_daily_jobs, run_one

TODAY = date(2030, 6, 10)  # far from the seed dates, so only test rows match


def login(client, email):
    assert client.post("/api/auth/login", json={"email": email, "password": "123456"}).status_code == 200


def add_milestone(db, milestone_id="mil_test_01", due=TODAY + timedelta(days=1), status="in_progress"):
    db.execute(text("UPDATE projects SET status = 'in_progress' WHERE id = 'prj_001'"))
    db.execute(
        text(
            """
            INSERT INTO milestones (id, project_id, title, description, due_date, status, "order")
            VALUES (:id, 'prj_001', 'Launch assets', 'Final launch assets', :due, :status, 99)
            """
        ),
        {"id": milestone_id, "due": due, "status": status},
    )


class TestQueue:
    def test_enqueue_dedupes(self, db_session):
        first = queue.enqueue(db_session, "scan_team_overload", {}, dedupe_key="k-1")
        second = queue.enqueue(db_session, "scan_team_overload", {}, dedupe_key="k-1")
        assert first is not None and second is None

    def test_claim_runs_due_jobs_only(self, db_session):
        db_session.execute(text("DELETE FROM jobs"))
        queue.enqueue(db_session, "scan_team_overload", {"today": TODAY.isoformat()})
        job = queue.claim_next(db_session, "w1")
        assert job is not None and job.kind == "scan_team_overload" and job.attempts == 1
        assert queue.claim_next(db_session, "w2") is None  # nothing else due

    def test_failed_job_is_retried_with_backoff_then_fails(self, db_session):
        db_session.execute(text("DELETE FROM jobs"))
        job_id = queue.enqueue(db_session, "no_such_kind", {}, max_attempts=2)
        first = run_one(db_session, "w1")
        assert first["status"] == "error"
        status, run_at_later = db_session.execute(
            text("SELECT status, run_at > NOW() FROM jobs WHERE id = :id"), {"id": job_id}
        ).fetchone()
        assert status == "queued" and run_at_later  # backoff pushed it into the future
        db_session.execute(text("UPDATE jobs SET run_at = NOW() - interval '1 minute' WHERE id = :id"), {"id": job_id})
        run_one(db_session, "w1")
        status, error = db_session.execute(
            text("SELECT status, last_error FROM jobs WHERE id = :id"), {"id": job_id}
        ).fetchone()
        assert status == "failed" and "unknown job kind" in error

    def test_stale_running_jobs_are_requeued(self, db_session):
        job_id = queue.enqueue(db_session, "scan_team_overload", {})
        db_session.execute(
            text("UPDATE jobs SET status = 'running', locked_at = NOW() - interval '1 hour' WHERE id = :id"),
            {"id": job_id},
        )
        assert queue.requeue_stale(db_session) >= 1

    def test_daily_jobs_are_enqueued_once_per_day(self, db_session):
        db_session.execute(text("DELETE FROM jobs"))
        assert len(enqueue_daily_jobs(db_session, TODAY)) == 3
        assert enqueue_daily_jobs(db_session, TODAY) == []


class TestHandlers:
    def test_milestone_due_tomorrow_notifies_pm_once(self, db_session):
        add_milestone(db_session)
        first = scan_milestone_deadlines(db_session, {"today": TODAY.isoformat()})
        again = scan_milestone_deadlines(db_session, {"today": TODAY.isoformat()})
        assert first["notified"] >= 1 and again["notified"] == 0
        row = db_session.execute(
            text("SELECT user_id, severity, title FROM notifications WHERE link = '/milestones/mil_test_01'")
        ).fetchone()
        assert row.user_id == "usr_003" and row.severity == "urgent" and "Launch assets" in row.title

    def test_completed_milestones_are_ignored(self, db_session):
        add_milestone(db_session, "mil_test_02", status="completed")
        scan_milestone_deadlines(db_session, {"today": TODAY.isoformat()})
        n = db_session.execute(
            text("SELECT COUNT(*) FROM notifications WHERE link = '/milestones/mil_test_02'")
        ).scalar()
        assert n == 0

    def test_pending_timesheets_summarised_per_manager(self, db_session):
        db_session.execute(text("UPDATE timesheet_entries SET status = 'approved'"))
        task_id = db_session.execute(text("SELECT id FROM tasks WHERE project_id = 'prj_001' LIMIT 1")).scalar()
        db_session.execute(
            text(
                """
                INSERT INTO timesheet_entries (id, user_id, task_id, project_id, date, hours, description, status, submitted_at)
                VALUES ('tse_test_01', 'usr_005', :task, 'prj_001', :d, 6.5, 'Design work', 'submitted', :submitted)
                """
            ),
            {"task": task_id, "d": TODAY - timedelta(days=5), "submitted": TODAY - timedelta(days=4)},
        )
        result = scan_pending_timesheets(db_session, {"today": TODAY.isoformat()})
        assert result == {"managers": 1, "notified": 1}

    def test_overload_warning_when_work_exceeds_capacity(self, db_session):
        db_session.execute(text("UPDATE tasks SET status = 'done'"))
        db_session.execute(text("UPDATE users SET weekly_capacity = 10 WHERE id = 'usr_005'"))
        milestone = db_session.execute(text("SELECT id FROM milestones WHERE project_id = 'prj_001' LIMIT 1")).scalar()
        for i in range(2):
            db_session.execute(
                text(
                    """
                    INSERT INTO tasks (id, project_id, milestone_id, title, description, assigned_to, status,
                                       estimated_hours, logged_hours, due_date)
                    VALUES (:id, 'prj_001', :m, 'Big task', 'x', 'usr_005', 'todo', 8, 0, :due)
                    """
                ),
                {"id": f"tsk_test_{i}", "m": milestone, "due": TODAY + timedelta(days=2)},
            )
        result = scan_team_overload(db_session, {"today": TODAY.isoformat()})
        assert result["overloaded"] == 1 and result["notified"] == 1


class TestCronEndpoint:
    def test_requires_secret(self, client):
        assert client.post("/api/jobs/run").status_code == 401
        assert client.post("/api/jobs/run", headers={"X-Cron-Secret": "wrong"}).status_code == 401

    def test_runs_due_jobs(self, client, db_session):
        db_session.execute(text("DELETE FROM jobs"))
        res = client.post("/api/jobs/run", headers={"X-Cron-Secret": "test-cron-secret"})
        assert res.status_code == 200, res.text
        body = res.json()
        assert body["enqueued"] == 3
        assert {r["kind"] for r in body["ran"]} == {"scan_milestone_deadlines", "scan_pending_timesheets", "scan_team_overload"}
        assert all(r["status"] == "done" for r in body["ran"])

    def test_job_list_is_admin_only(self, client):
        login(client, "pm@agency.com")
        assert client.get("/api/jobs/").status_code == 403
        client.cookies.clear()
        login(client, "ops@agency.com")
        assert client.get("/api/jobs/").status_code == 200
