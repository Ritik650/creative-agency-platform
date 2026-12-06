"""
Job handlers. Each takes a DB session and the job payload and returns a small
result dict that is stored on the job row.

The scheduled scans create in-app notifications using the existing
notification types, and skip anything already notified so a re-run is safe.
"""

from __future__ import annotations

import uuid
from datetime import date, timedelta
from typing import Any, Callable

from sqlalchemy import text
from sqlalchemy.orm import Session

Handler = Callable[[Session, dict[str, Any]], dict[str, Any]]


def _new_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:12]}"


def _today(payload: dict[str, Any]) -> date:
    # Payload may pin the date (used by tests and manual re-runs).
    return date.fromisoformat(payload["today"]) if payload.get("today") else date.today()


def _notify_once(
    session: Session,
    *,
    user_id: str,
    type_: str,
    title: str,
    message: str,
    severity: str,
    link: str,
    window: str = "day",
) -> bool:
    """Insert a notification unless the same user/type/link was already notified
    in the current calendar `window` ('day' or 'week')."""
    if window not in ("day", "week"):
        raise ValueError("window must be 'day' or 'week'")
    exists = session.execute(
        text(
            """
            SELECT 1 FROM notifications
             WHERE user_id = :user_id AND type = :type AND link = :link
               AND created_at >= date_trunc(:window, NOW())
             LIMIT 1
            """
        ),
        {"user_id": user_id, "type": type_, "link": link, "window": window},
    ).fetchone()
    if exists:
        return False
    session.execute(
        text(
            """
            INSERT INTO notifications (id, user_id, type, title, message, severity, read, created_at, link)
            VALUES (:id, :user_id, :type, :title, :message, :severity, false, NOW(), :link)
            """
        ),
        {
            "id": _new_id("ntf"),
            "user_id": user_id,
            "type": type_,
            "title": title[:255],
            "message": message,
            "severity": severity,
            "link": link,
        },
    )
    return True


def scan_milestone_deadlines(session: Session, payload: dict[str, Any]) -> dict[str, Any]:
    """Warn project managers about open milestones due within the next N days."""
    today = _today(payload)
    days = int(payload.get("days_ahead", 3))
    rows = session.execute(
        text(
            """
            SELECT m.id, m.title, m.due_date, p.name, p.project_manager_id
              FROM milestones m
              JOIN projects p ON p.id = m.project_id
             WHERE m.status IN ('pending', 'in_progress')
               AND p.status NOT IN ('completed', 'cancelled')
               AND m.due_date BETWEEN :today AND :until
            """
        ),
        {"today": today, "until": today + timedelta(days=days)},
    ).fetchall()
    created = 0
    for milestone_id, title, due, project_name, pm_id in rows:
        days_left = (due - today).days
        when = "today" if days_left == 0 else f"in {days_left} day{'s' if days_left != 1 else ''}"
        created += _notify_once(
            session,
            user_id=pm_id,
            type_="milestone_deadline",
            title=f"Milestone due {when}: {title}",
            message=f"'{title}' in {project_name} is due on {due.isoformat()} and is not completed yet.",
            severity="urgent" if days_left <= 1 else "warning",
            link=f"/milestones/{milestone_id}",
        )
    return {"checked": len(rows), "notified": created}


def scan_pending_timesheets(session: Session, payload: dict[str, Any]) -> dict[str, Any]:
    """Remind project managers about timesheets waiting for approval for 2+ days."""
    today = _today(payload)
    rows = session.execute(
        text(
            """
            SELECT p.project_manager_id, COUNT(*) AS n, SUM(t.hours) AS hours
              FROM timesheet_entries t
              JOIN projects p ON p.id = t.project_id
             WHERE t.status = 'submitted'
               AND t.submitted_at IS NOT NULL
               AND t.submitted_at < :cutoff
             GROUP BY p.project_manager_id
            """
        ),
        {"cutoff": today - timedelta(days=int(payload.get("older_than_days", 2)))},
    ).fetchall()
    created = 0
    for pm_id, count, hours in rows:
        created += _notify_once(
            session,
            user_id=pm_id,
            type_="timesheet_pending",
            title=f"{count} timesheet entr{'y' if count == 1 else 'ies'} awaiting approval",
            message=f"{count} submitted entr{'y' if count == 1 else 'ies'} ({hours} h) have waited more than 2 days for your review.",
            severity="warning",
            link="/timesheets",
        )
    return {"managers": len(rows), "notified": created}


def scan_team_overload(session: Session, payload: dict[str, Any]) -> dict[str, Any]:
    """Flag team members whose remaining hours due in the next 7 days exceed weekly capacity."""
    today = _today(payload)
    rows = session.execute(
        text(
            """
            SELECT u.id, u.name, u.weekly_capacity,
                   SUM(GREATEST(t.estimated_hours - t.logged_hours, 0)) AS remaining,
                   ARRAY_AGG(DISTINCT p.project_manager_id) AS managers
              FROM tasks t
              JOIN users u ON u.id = t.assigned_to
              JOIN projects p ON p.id = t.project_id
             WHERE u.role = 'team_member'
               AND t.status <> 'done'
               AND t.due_date BETWEEN :today AND :until
             GROUP BY u.id, u.name, u.weekly_capacity
            HAVING SUM(GREATEST(t.estimated_hours - t.logged_hours, 0)) > u.weekly_capacity
            """
        ),
        {"today": today, "until": today + timedelta(days=7)},
    ).fetchall()
    created = 0
    for user_id, name, capacity, remaining, managers in rows:
        for pm_id in managers:
            created += _notify_once(
                session,
                user_id=pm_id,
                type_="overload_warning",
                title=f"{name} is over capacity this week",
                message=f"{name} has {remaining} h of open work due in the next 7 days against a {capacity} h weekly capacity.",
                severity="warning",
                link=f"/team/member/{user_id}",
                window="week",
            )
    return {"overloaded": len(rows), "notified": created}


HANDLERS: dict[str, Handler] = {
    "scan_milestone_deadlines": scan_milestone_deadlines,
    "scan_pending_timesheets": scan_pending_timesheets,
    "scan_team_overload": scan_team_overload,
}

# Jobs enqueued once per day by the scheduler (dedupe key = kind + date).
DAILY_JOBS: list[str] = list(HANDLERS)
