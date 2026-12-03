import json
import os

DOCS_DIR = "docs"
STORE_FILE = "knowledge_store.json"


def read_text_file(path):
  with open(path, "r", encoding="utf-8", errors="ignore") as f:
    return f.read()


def read_pdf_file(path):
  try:
    from pypdf import PdfReader

    reader = PdfReader(path)
    pages = []
    for idx, page in enumerate(reader.pages, start=1):
      txt = (page.extract_text() or "").strip()
      if txt:
        pages.append((idx, txt))
    return pages
  except Exception:
    return []


def chunk_text(text, chunk_size=350):
  words = text.split()
  chunks = []
  for i in range(0, len(words), chunk_size):
    part = " ".join(words[i : i + chunk_size]).strip()
    if part:
      chunks.append(part)
  return chunks


def run_ingest():
  os.makedirs(DOCS_DIR, exist_ok=True)
  records = []

  for filename in os.listdir(DOCS_DIR):
    full_path = os.path.join(DOCS_DIR, filename)
    if not os.path.isfile(full_path):
      continue

    lower = filename.lower()
    if lower.endswith(".txt"):
      content = read_text_file(full_path)
      for idx, ch in enumerate(chunk_text(content), start=1):
        records.append({"file": filename, "page": idx, "text": ch})
    elif lower.endswith(".pdf"):
      for page_num, page_text in read_pdf_file(full_path):
        for ch in chunk_text(page_text):
          records.append({"file": filename, "page": page_num, "text": ch})

  with open(STORE_FILE, "w", encoding="utf-8") as f:
    json.dump(records, f, ensure_ascii=False, indent=2)

  print(f"تم تخزين {len(records)} جزء بنجاح في {STORE_FILE}.")


if __name__ == "__main__":
  run_ingest()