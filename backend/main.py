from __future__ import annotations

import json
import os
import sqlite3
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")
DATA_FILE = ROOT / "backend" / "data" / "learning_content.json"
DB_FILE = ROOT / "data" / "learning.db"
WEB_DIR = ROOT / "web"
content = json.loads(DATA_FILE.read_text(encoding="utf-8"))
app = FastAPI(title="学伴 AI 学习教练 API", version="0.1.0", description="本地试用 API。请勿在未配置认证时暴露到公网。")
app.mount("/static", StaticFiles(directory=str(WEB_DIR)), name="static")


def connection() -> sqlite3.Connection:
    DB_FILE.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn


@app.on_event("startup")
def initialize_db() -> None:
    with connection() as conn:
        conn.execute("""CREATE TABLE IF NOT EXISTS attempts (
          id INTEGER PRIMARY KEY AUTOINCREMENT, student_id TEXT NOT NULL, question_id TEXT NOT NULL,
          topic_id TEXT NOT NULL, chosen_index INTEGER NOT NULL, correct INTEGER NOT NULL,
          hints_used INTEGER NOT NULL DEFAULT 0, created_at TEXT NOT NULL)""")


class AttemptIn(BaseModel):
    student_id: str = Field(default="local-demo", max_length=80)
    question_id: str
    chosen_index: int = Field(ge=0, le=20)
    hints_used: int = Field(default=0, ge=0, le=10)


class ChatIn(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    topic_id: str | None = None


class ChatOut(BaseModel):
    reply: str
    model: str
    grounded_topic: str | None = None


def call_model(message: str, topic: dict[str, Any] | None) -> str | None:
    base = os.getenv("LLM_BASE_URL", "").strip().rstrip("/")
    key = os.getenv("LLM_API_KEY", "").strip()
    model = os.getenv("LLM_MODEL", "").strip()
    if not (base and key and model):
        return None
    system = "你是一位温和、耐心的小学数学学习教练。先用启发式问题和提示帮助学生思考，不直接替学生完成作业；解释适龄、准确、简短。若依据不足，坦诚说明。"
    if topic:
        system += f" 当前知识点：{topic['title']}。学习目标：{topic['objective']}。"
    payload = json.dumps({"model": model, "messages": [{"role": "system", "content": system}, {"role": "user", "content": message}], "temperature": 0.4}, ensure_ascii=False).encode()
    request = urllib.request.Request(base + "/chat/completions", data=payload, headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(request, timeout=int(os.getenv("LLM_TIMEOUT_SECONDS", "25"))) as response:
            data = json.loads(response.read().decode("utf-8"))
            return data["choices"][0]["message"]["content"]
    except (urllib.error.URLError, TimeoutError, KeyError, ValueError, IndexError, OSError):
        return None


@app.get("/", include_in_schema=False)
def home() -> FileResponse:
    return FileResponse(WEB_DIR / "index.html")


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok", "model": "configured" if all(os.getenv(k) for k in ("LLM_BASE_URL", "LLM_API_KEY", "LLM_MODEL")) else "local-fallback"}


@app.get("/api/catalog")
def catalog() -> dict[str, Any]:
    return {"schemaVersion": content["schemaVersion"], "datasetVersion": content["datasetVersion"], "notice": content["notice"], "topics": content["topics"]}


@app.get("/api/topics/{topic_id}")
def topic_detail(topic_id: str) -> dict[str, Any]:
    topic = next((t for t in content["topics"] if t["id"] == topic_id), None)
    if not topic:
        raise HTTPException(404, "未找到该知识点")
    return {**topic, "questions": [q for q in content["questions"] if q["topicId"] == topic_id]}


@app.get("/api/questions/next")
def next_question(topic_id: str | None = None) -> dict[str, Any]:
    candidates = [q for q in content["questions"] if topic_id is None or q["topicId"] == topic_id]
    if not candidates:
        raise HTTPException(404, "当前知识点暂无演示练习")
    return candidates[0]


@app.post("/api/attempts")
def record_attempt(attempt: AttemptIn) -> dict[str, Any]:
    q = next((q for q in content["questions"] if q["id"] == attempt.question_id), None)
    if not q:
        raise HTTPException(404, "题目不存在")
    correct = int(attempt.chosen_index == q["answerIndex"])
    now = datetime.now(timezone.utc).isoformat()
    with connection() as conn:
        cur = conn.execute("INSERT INTO attempts(student_id,question_id,topic_id,chosen_index,correct,hints_used,created_at) VALUES(?,?,?,?,?,?,?)", (attempt.student_id, q["id"], q["topicId"], attempt.chosen_index, correct, attempt.hints_used, now))
        attempt_id = cur.lastrowid
    return {"id": attempt_id, "correct": bool(correct), "explanation": q["explanation"], "recordedAt": now}


@app.get("/api/progress")
def progress(student_id: str = "local-demo") -> dict[str, Any]:
    with connection() as conn:
        rows = conn.execute("SELECT topic_id, COUNT(*) total, SUM(correct) correct, MAX(created_at) last_seen FROM attempts WHERE student_id=? GROUP BY topic_id", (student_id,)).fetchall()
    by_topic = {r["topic_id"]: {"attempts": r["total"], "correct": r["correct"], "rate": round(r["correct"] / r["total"], 2), "lastSeen": r["last_seen"], "mastery": "待复测" if r["total"] < 2 else ("稳定掌握" if r["correct"] / r["total"] >= .8 else "需要巩固")} for r in rows}
    total = sum(v["attempts"] for v in by_topic.values())
    correct = sum(v["correct"] for v in by_topic.values())
    return {"studentId": student_id, "attempts": total, "accuracy": round(correct / total, 2) if total else 0, "byTopic": by_topic, "notice": "演示版规则仅用于体验；需要多题、延迟复测和审核数据后才能评估掌握度。"}


@app.post("/api/chat", response_model=ChatOut)
def chat(body: ChatIn) -> ChatOut:
    topic = next((t for t in content["topics"] if t["id"] == body.topic_id), None) if body.topic_id else None
    if body.topic_id and not topic:
        raise HTTPException(404, "未找到关联知识点")
    response = call_model(body.message, topic)
    if response:
        return ChatOut(reply=response, model=os.getenv("LLM_MODEL", "configured-model"), grounded_topic=topic["id"] if topic else None)
    title = topic["title"] if topic else "这个问题"
    fallback = f"我们一起慢慢想一想：{title}。先告诉我你已经知道什么，或者把题目中的数字和条件圈出来？我会先给你一个小提示，再根据你的想法继续讲。\n\n提示：当前使用本地演示回复；如需真实模型，请在服务端配置 .env。"
    return ChatOut(reply=fallback, model="local-guided-demo", grounded_topic=topic["id"] if topic else None)
