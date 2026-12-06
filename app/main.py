import os
import uuid
from contextlib import asynccontextmanager

import boto3
from botocore.exceptions import BotoCoreError, ClientError
from fastapi import Depends, FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from database import Base, engine, get_db, wait_for_db
from models import Task

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
templates = Jinja2Templates(directory=os.path.join(BASE_DIR, "templates"))

MAX_UPLOAD_BYTES = 10 * 1024 * 1024  # 10 Mo


@asynccontextmanager
async def lifespan(_: FastAPI):
    wait_for_db()
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(title="Mini-projet 2 - Cloud", lifespan=lifespan)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/", response_class=HTMLResponse)
def index(
    request: Request,
    db: Session = Depends(get_db),
    uploaded: str | None = None,
    error: str | None = None,
):
    tasks = db.query(Task).order_by(Task.created_at.desc()).all()
    files: list[str] = []
    bucket = os.getenv("S3_BUCKET", "").strip()
    if bucket:
        try:
            s3 = boto3.client("s3", region_name=os.getenv("AWS_REGION", "eu-west-3"))
            response = s3.list_objects_v2(Bucket=bucket, Prefix="uploads/", MaxKeys=20)
            files = [obj["Key"] for obj in response.get("Contents", [])]
        except (BotoCoreError, ClientError) as exc:
            print(f"[s3] impossible de lister les fichiers : {exc}", flush=True)

    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "tasks": tasks,
            "files": files,
            "uploaded": uploaded,
            "error": error,
        },
    )


@app.post("/tasks")
def create_task(
    title: str = Form(...),
    description: str = Form(""),
    db: Session = Depends(get_db),
):
    title = title.strip()
    if not title:
        return RedirectResponse("/?error=Le+titre+est+obligatoire", status_code=303)
    db.add(Task(title=title[:200], description=description.strip()))
    db.commit()
    return RedirectResponse("/", status_code=303)


@app.post("/tasks/{task_id}/toggle")
def toggle_task(task_id: int, db: Session = Depends(get_db)):
    task = db.get(Task, task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Tâche introuvable")
    task.done = not task.done
    db.commit()
    return RedirectResponse("/", status_code=303)


@app.post("/tasks/{task_id}/delete")
def delete_task(task_id: int, db: Session = Depends(get_db)):
    task = db.get(Task, task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Tâche introuvable")
    db.delete(task)
    db.commit()
    return RedirectResponse("/", status_code=303)


@app.post("/upload")
async def upload_file(file: UploadFile = File(...)):
    bucket = os.getenv("S3_BUCKET", "").strip()
    if not bucket:
        return RedirectResponse("/?error=S3_BUCKET+non+configure", status_code=303)

    data = await file.read()
    if not data:
        return RedirectResponse("/?error=Fichier+vide", status_code=303)
    if len(data) > MAX_UPLOAD_BYTES:
        return RedirectResponse("/?error=Fichier+trop+volumineux+(max+10+Mo)", status_code=303)

    key = f"uploads/{uuid.uuid4().hex}-{os.path.basename(file.filename or 'fichier')}"
    try:
        s3 = boto3.client("s3", region_name=os.getenv("AWS_REGION", "eu-west-3"))
        s3.put_object(
            Bucket=bucket,
            Key=key,
            Body=data,
            ContentType=file.content_type or "application/octet-stream",
        )
    except (BotoCoreError, ClientError) as exc:
        print(f"[s3] upload échoué : {exc}", flush=True)
        return RedirectResponse("/?error=Upload+S3+echoue", status_code=303)

    return RedirectResponse("/?uploaded=1", status_code=303)
