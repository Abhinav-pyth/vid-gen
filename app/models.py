"""Project/job data model with SQLite backend."""

import json
import os
import sqlite3
import uuid
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field

from app.config import settings


class JobStatus(str, Enum):
    """Project job status."""
    PENDING = "pending"
    PLANNING = "planning"
    GENERATING = "generating"
    ANIMATING = "animating"
    NARRATING = "narrating"
    MIXING = "mixing"
    COMPILING = "compiling"
    COMPLETED = "completed"
    FAILED = "failed"


class CharacterPrefs(BaseModel):
    """Character design preferences."""
    style: str = "cartoon"
    description: Optional[str] = None
    primary_color: Optional[str] = None
    secondary_color: Optional[str] = None


class ProjectCreate(BaseModel):
    """Request body for creating a new project."""
    story_text: str
    audio_script: Optional[str] = None
    character_prefs: Optional[CharacterPrefs] = None
    animation_quality: Optional[str] = "kenburns"
    youtube_upload: Optional[bool] = False


class ProjectResponse(BaseModel):
    """Response model for project data."""
    id: str
    status: str
    story_text: str
    audio_script: Optional[str] = None
    character_prefs: Optional[dict] = None
    scenes: Optional[list] = None
    current_scene: int = 0
    total_scenes: int = 0
    error: Optional[str] = None
    output_path: Optional[str] = None
    created_at: str


def _get_db_path() -> str:
    """Get the database file path, creating parent directory if needed."""
    db_path = settings.database_path
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)
    return db_path


def init_db(db_path: Optional[str] = None) -> None:
    """Initialize the SQLite database and create tables."""
    path = db_path or _get_db_path()
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    conn = sqlite3.connect(path)
    try:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS projects (
                id TEXT PRIMARY KEY,
                status TEXT NOT NULL DEFAULT 'pending',
                story_text TEXT NOT NULL,
                audio_script TEXT,
                character_prefs TEXT,
                scenes TEXT,
                current_scene INTEGER DEFAULT 0,
                total_scenes INTEGER DEFAULT 0,
                error TEXT,
                output_path TEXT,
                created_at TEXT NOT NULL
            )
        """)
        conn.commit()
    finally:
        conn.close()


def create_project(data: ProjectCreate, db_path: Optional[str] = None) -> ProjectResponse:
    """Create a new project in the database."""
    path = db_path or _get_db_path()
    project_id = str(uuid.uuid4())[:8]
    now = datetime.now(timezone.utc).isoformat()
    char_prefs_json = None
    if data.character_prefs:
        char_prefs_json = json.dumps(data.character_prefs.model_dump())

    conn = sqlite3.connect(path)
    try:
        conn.execute(
            """INSERT INTO projects (id, status, story_text, audio_script, character_prefs, created_at)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (project_id, JobStatus.PENDING.value, data.story_text,
             data.audio_script, char_prefs_json, now)
        )
        conn.commit()
    finally:
        conn.close()

    return ProjectResponse(
        id=project_id,
        status=JobStatus.PENDING.value,
        story_text=data.story_text,
        audio_script=data.audio_script,
        character_prefs=data.character_prefs.model_dump() if data.character_prefs else None,
        created_at=now,
    )


def get_project(project_id: str, db_path: Optional[str] = None) -> Optional[ProjectResponse]:
    """Get a project by ID."""
    path = db_path or _get_db_path()
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    try:
        row = conn.execute(
            "SELECT * FROM projects WHERE id = ?", (project_id,)
        ).fetchone()
        if not row:
            return None
        return ProjectResponse(
            id=row["id"],
            status=row["status"],
            story_text=row["story_text"],
            audio_script=row["audio_script"],
            character_prefs=json.loads(row["character_prefs"]) if row["character_prefs"] else None,
            scenes=json.loads(row["scenes"]) if row["scenes"] else None,
            current_scene=row["current_scene"],
            total_scenes=row["total_scenes"],
            error=row["error"],
            output_path=row["output_path"],
            created_at=row["created_at"],
        )
    finally:
        conn.close()


def update_project(project_id: str, updates: dict[str, Any], db_path: Optional[str] = None) -> Optional[ProjectResponse]:
    """Update project fields. JSON fields (character_prefs, scenes) are auto-serialized."""
    path = db_path or _get_db_path()
    conn = sqlite3.connect(path)
    try:
        set_clauses = []
        values = []
        for key, value in updates.items():
            set_clauses.append(f"{key} = ?")
            if key in ("character_prefs", "scenes") and value is not None:
                values.append(json.dumps(value))
            else:
                values.append(value)
        values.append(project_id)

        conn.execute(
            f"UPDATE projects SET {', '.join(set_clauses)} WHERE id = ?",
            values
        )
        conn.commit()
    finally:
        conn.close()

    return get_project(project_id, db_path)
