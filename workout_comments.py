import os
import sqlite3
from contextlib import closing, contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, HTTPException, Path as ApiPath, Response
from pydantic import BaseModel, ConfigDict, Field

router = APIRouter(prefix="/workouts", tags=["Workout-Kommentare"])
DATABASE = Path(
    os.getenv("WORKOUT_COMMENTS_DB_PATH")
    or Path(__file__).with_name("workout_comments.sqlite3")
).resolve()
WorkoutId = Annotated[str, ApiPath(pattern=r"^[a-z0-9][a-z0-9-]{0,63}$")]


class CommentText(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    name: str = Field(min_length=1, max_length=40)
    text: str = Field(min_length=1, max_length=500)


class CommentSubmission(CommentText):
    submission_id: UUID


class WorkoutComment(CommentText):
    id: int
    created_at: datetime


@contextmanager
def comment_database():
    with closing(sqlite3.connect(DATABASE, timeout=5)) as db, db:
        db.row_factory = sqlite3.Row
        db.execute("""
            CREATE TABLE IF NOT EXISTS workout_comments (
                id INTEGER PRIMARY KEY,
                workout_id TEXT NOT NULL,
                submission_id TEXT NOT NULL UNIQUE,
                name TEXT NOT NULL,
                text TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)
        db.execute("""
            CREATE INDEX IF NOT EXISTS comments_by_workout
            ON workout_comments (workout_id, id DESC)
        """)
        yield db


@router.get("/{workout_id}/comments")
def list_comments(workout_id: WorkoutId) -> list[WorkoutComment]:
    with comment_database() as db:
        rows = db.execute(
            """
            SELECT id, name, text, created_at FROM workout_comments
            WHERE workout_id = ? ORDER BY id DESC LIMIT 50
            """,
            (workout_id,),
        ).fetchall()
    return [WorkoutComment.model_validate(dict(row)) for row in rows]


@router.post("/{workout_id}/comments", status_code=201)
def add_comment(workout_id: WorkoutId, draft: CommentSubmission, response: Response) -> WorkoutComment:
    with comment_database() as db:
        result = db.execute(
            """
            INSERT INTO workout_comments (workout_id, submission_id, name, text, created_at)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(submission_id) DO NOTHING
            """,
            (workout_id, str(draft.submission_id), draft.name, draft.text, datetime.now(timezone.utc).isoformat()),
        )
        row = db.execute(
            "SELECT * FROM workout_comments WHERE submission_id = ?",
            (str(draft.submission_id),),
        ).fetchone()
        if (row["workout_id"], row["name"], row["text"]) != (workout_id, draft.name, draft.text):
            raise HTTPException(status_code=409, detail="Dieser Kommentar wurde bereits anders gespeichert.")
        if result.rowcount == 0:
            response.status_code = 200
        return WorkoutComment.model_validate(dict(row))
