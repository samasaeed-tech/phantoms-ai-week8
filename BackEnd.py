import json
import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

STORE_FILE = "knowledge_store.json"

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class AskRequest(BaseModel):
  question: str


def load_store():
  if not os.path.exists(STORE_FILE):
    return []
  with open(STORE_FILE, "r", encoding="utf-8") as f:
    return json.load(f)


def search_store(question: str):
  records = load_store()
  words = [w.strip().lower() for w in question.split() if len(w.strip()) > 1]
  if not words:
    return []

  scored = []
  for item in records:
    text = (item.get("text") or "").lower()
    score = sum(1 for w in words if w in text)
    if score > 0:
      scored.append((score, item))

  scored.sort(key=lambda x: x[0], reverse=True)
  return [item for _, item in scored[:2]]


@app.post("/ask")
def ask(data: AskRequest):
  question = (data.question or "").strip()
  if not question:
    return {
        "answer": "من فضلك اكتب سؤالاً واضحاً.",
        "sources": [],
        "status": "not_found",
    }

  try:
    matches = search_store(question)
    if not matches:
      return {
          "answer": "لم أجد معلومة مناسبة لهذا السؤال في المستندات المخزنة.",
          "sources": [],
          "status": "not_found",
      }

    best = matches[0]
    sources = [
        {"file": m.get("file", "unknown"), "page": m.get("page", 1)}
        for m in matches
    ]

    return {
        "answer": best.get("text", ""),
        "sources": sources,
        "status": "answered",
    }
  except Exception:
    return {
        "answer": "حدث خطأ أثناء البحث في المستندات.",
        "sources": [],
        "status": "not_found",
    }