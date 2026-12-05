import base64
import json
import os
from datetime import datetime
from pathlib import Path
from typing import Literal

import resend
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, EmailStr, Field

from request_logging import add_request_logging
from shop_catalog import DEMO_CATALOG, ShopCatalog
from workout_comments import router as workout_comments_router

resend.api_key = os.getenv("RESEND_API_KEY")
if not resend.api_key:
    raise RuntimeError("RESEND_API_KEY nicht gesetzt")

app = FastAPI()
app.include_router(workout_comments_router)
add_request_logging(app, service="products", path_prefix="/api/v1/products")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "https://pythonfitness.de",
        "https://www.pythonfitness.de",
        "http://localhost:5500",
        "http://127.0.0.1:5500",
    ],
    allow_methods=["*"],
    allow_headers=["*"],
)

DATA_FILE = Path("exercises.json")
WORKOUT_EXERCISES_FILE = Path(__file__).with_name("workout_exercises.json")
LEADS_FILE = Path("leads.json")
PDF_PATH = Path("files/handstand.pdf")


def read_json_list(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return json.loads(path.read_text(encoding="utf-8"))


def write_json_list(path: Path, entries: list[dict]) -> None:
    path.write_text(
        json.dumps(entries, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )


@app.get("/")
def root():
    return {"status": "Python Fitness Backend läufttttt"}


@app.get("/api/v1/products", tags=["Shop-Demo"])
def get_shop_products() -> ShopCatalog:
    return DEMO_CATALOG


class Exercise(BaseModel):
    title: str
    category: str


@app.get("/exercises")
def get_exercises():
    return read_json_list(DATA_FILE)


@app.post("/exercises")
def add_exercise(exercise: Exercise):
    exercises = read_json_list(DATA_FILE)
    next_id = max((entry["id"] for entry in exercises), default=0) + 1

    new_exercise = {
        "id": next_id,
        "title": exercise.title,
        "category": exercise.category,
    }

    exercises.append(new_exercise)
    write_json_list(DATA_FILE, exercises)

    return new_exercise


class WorkoutExercise(BaseModel):
    name: str = Field(min_length=1)
    hinweis: str = Field(min_length=1)
    equipment: Literal["hanteln", "band", "kettlebell", "stuhl", "kabel", "rad"] | None = None
    schulter: bool = False


class WorkoutExerciseCatalog(BaseModel):
    flexibility: list[WorkoutExercise]
    metcon: list[WorkoutExercise]
    pump: list[WorkoutExercise]


@app.get(
    "/workout-exercises",
    response_model=WorkoutExerciseCatalog,
    response_model_exclude_none=True,
)
def get_workout_exercises():
    return WorkoutExerciseCatalog.model_validate_json(
        WORKOUT_EXERCISES_FILE.read_text(encoding="utf-8"),
    )


class SignupRequest(BaseModel):
    email: EmailStr


@app.post("/signup")
def signup(data: SignupRequest):
    leads = read_json_list(LEADS_FILE)
    leads.append({
        "email": data.email,
        "created": datetime.utcnow().isoformat(),
    })

    write_json_list(LEADS_FILE, leads)

    try:
        send_pdf_via_email(data.email)
    except Exception as error:
        raise HTTPException(status_code=500, detail=str(error)) from error

    return {
        "message": "Danke für deine E-Mail.",
    }

def send_pdf_via_email(to_email: str) -> None:
    encoded_pdf = base64.b64encode(PDF_PATH.read_bytes()).decode("utf-8")

    response = resend.Emails.send({
        "from": "onboarding@pythonfitness.de",
        "to": to_email,
        "subject": "Dein Handstand Guide von Python Fitness",
        "html": """
            <p>Hallo,</p>
            <p>Hier ist dein Handstand Guide.</p>
            <p>Viel Spaß beim Training!</p>
        """,
        "attachments": [
            {
                "filename": "handstand.pdf",
                "content": encoded_pdf,
                "encoding": "base64",
            }
        ]
    })

    print("Resend Response:", response)
