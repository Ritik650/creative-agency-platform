"""
Breadcrumb lookup API endpoint.

GET /api/breadcrumbs/lookup — Get names for multiple entity IDs
"""

from typing import Annotated

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_user
from app.db.dependencies import get_db

router = APIRouter()


class EntityName(BaseModel):
    id: str
    name: str


class BreadcrumbLookupResponse(BaseModel):
    projects: list[EntityName] = []
    tasks: list[EntityName] = []
    milestones: list[EntityName] = []
    budgets: list[EntityName] = []
    briefs: list[EntityName] = []


@router.get(
    "/lookup",
    response_model=BreadcrumbLookupResponse,
    summary="Lookup breadcrumb names",
    description="Get display names for entity IDs to use in breadcrumbs. Returns names for projects, tasks, milestones, budgets, and briefs.",
    openapi_extra={
        "x-user-stories": "Story 1.2 - Project Retrieval and Filtering, Story 3.3 - Client Data Isolation"
    },
)
def lookup_breadcrumbs(
    current_user: Annotated[dict, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    project_ids: Annotated[
        str | None, Query(description="Comma-separated project IDs")
    ] = None,
    task_ids: Annotated[
        str | None, Query(description="Comma-separated task IDs")
    ] = None,
    milestone_ids: Annotated[
        str | None, Query(description="Comma-separated milestone IDs")
    ] = None,
    budget_ids: Annotated[
        str | None, Query(description="Comma-separated budget IDs")
    ] = None,
    brief_ids: Annotated[
        str | None, Query(description="Comma-separated brief IDs")
    ] = None,
) -> BreadcrumbLookupResponse:
    result = BreadcrumbLookupResponse()

    if project_ids:
        ids = [pid.strip() for pid in project_ids.split(",") if pid.strip()]
        if ids:
            placeholders = ", ".join(f":pid_{i}" for i in range(len(ids)))
            params = {f"pid_{i}": pid for i, pid in enumerate(ids)}
            rows = db.execute(
                text(f"SELECT id, name FROM projects WHERE id IN ({placeholders})"),
                params,
            ).fetchall()
            result.projects = [EntityName(id=r[0], name=r[1]) for r in rows]

    if task_ids:
        ids = [tid.strip() for tid in task_ids.split(",") if tid.strip()]
        if ids:
            placeholders = ", ".join(f":tid_{i}" for i in range(len(ids)))
            params = {f"tid_{i}": tid for i, tid in enumerate(ids)}
            rows = db.execute(
                text(f"SELECT id, title FROM tasks WHERE id IN ({placeholders})"),
                params,
            ).fetchall()
            result.tasks = [EntityName(id=r[0], name=r[1]) for r in rows]

    if milestone_ids:
        ids = [mid.strip() for mid in milestone_ids.split(",") if mid.strip()]
        if ids:
            placeholders = ", ".join(f":mid_{i}" for i in range(len(ids)))
            params = {f"mid_{i}": mid for i, mid in enumerate(ids)}
            rows = db.execute(
                text(f"SELECT id, title FROM milestones WHERE id IN ({placeholders})"),
                params,
            ).fetchall()
            result.milestones = [EntityName(id=r[0], name=r[1]) for r in rows]

    if budget_ids:
        ids = [bid.strip() for bid in budget_ids.split(",") if bid.strip()]
        if ids:
            placeholders = ", ".join(f":bid_{i}" for i in range(len(ids)))
            params = {f"bid_{i}": bid for i, bid in enumerate(ids)}
            rows = db.execute(
                text(
                    f"SELECT id, title FROM budget_requests WHERE id IN ({placeholders})"
                ),
                params,
            ).fetchall()
            result.budgets = [EntityName(id=r[0], name=r[1]) for r in rows]

    if brief_ids:
        ids = [brid.strip() for brid in brief_ids.split(",") if brid.strip()]
        if ids:
            placeholders = ", ".join(f":brid_{i}" for i in range(len(ids)))
            params = {f"brid_{i}": brid for i, brid in enumerate(ids)}
            rows = db.execute(
                text(
                    f"SELECT id, current_version FROM briefs WHERE id IN ({placeholders})"
                ),
                params,
            ).fetchall()
            result.briefs = [EntityName(id=r[0], name=f"Brief v{r[1]}") for r in rows]

    return result
