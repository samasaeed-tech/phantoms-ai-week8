import json
import os

STORE_FILE = "knowledge_store.json"
GOLDEN_FILE = "golden_dataset.json"
OUTPUT_FILE = "eval_results.json"


def load_store():
  if not os.path.exists(STORE_FILE):
    return []
  with open(STORE_FILE, "r", encoding="utf-8") as f:
    return json.load(f)


def search_store_custom(records, question: str, top_k: int = 2):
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
  return [item for _, item in scored[:top_k]]


def run_version(records, dataset, top_k: int, min_overlap: int = 1):
  results = []
  hits = 0
  answerable_total = 0

  idk_total = 0
  idk_correct = 0

  for item in dataset:
    q = item["question"]
    q_type = item["type"]
    exp_file = item.get("expected_file")
    exp_page = item.get("expected_page")

    matches = search_store_custom(records, q, top_k=top_k)

    q_words = {
        w.strip("؟?.,!،").lower()
        for w in q.split()
        if len(w.strip("؟?.,!،")) > 1
    }
    filtered_matches = []
    for m in matches:
      txt = (m.get("text") or "").lower()
      overlap = sum(1 for w in q_words if w in txt)
      if overlap >= min_overlap:
        filtered_matches.append(m)

    if q_type == "unanswerable":
      idk_total += 1
      predicted_idk = len(filtered_matches) == 0
      if predicted_idk:
        idk_correct += 1
      answer_text = (
          "I don't know (لم يتم العثور على معلومة كافية في المستندات)"
          if predicted_idk
          else filtered_matches[0].get("text", "")
      )
      results.append({
          "id": item["id"],
          "type": q_type,
          "question": q,
          "expected_answer": item["expected_answer"],
          "system_answer": answer_text,
          "hit": None,
          "idk_correct": predicted_idk,
          "manual_rating": "",
          "llm_rating": "",
      })
    else:
      answerable_total += 1
      is_hit = any(
          (m.get("file") == exp_file)
          and (exp_page is None or m.get("page") == exp_page)
          for m in filtered_matches
      )
      if is_hit:
        hits += 1

      answer_text = (
          filtered_matches[0].get("text", "")
          if filtered_matches
          else "I don't know"
      )
      results.append({
          "id": item["id"],
          "type": q_type,
          "question": q,
          "expected_answer": item["expected_answer"],
          "expected_source": {"file": exp_file, "page": exp_page},
          "retrieved_sources": [
              {"file": m.get("file"), "page": m.get("page")}
              for m in filtered_matches
          ],
          "system_answer": answer_text,
          "hit": is_hit,
          "idk_correct": None,
          "manual_rating": "",
          "llm_rating": "",
      })

  hit_rate = (hits / answerable_total * 100) if answerable_total else 0.0
  idk_rate = (idk_correct / idk_total * 100) if idk_total else 0.0

  return {
      "top_k": top_k,
      "min_overlap": min_overlap,
      "hit_rate_percent": round(hit_rate, 2),
      "hits": f"{hits}/{answerable_total}",
      "idk_accuracy_percent": round(idk_rate, 2),
      "idk_correct": f"{idk_correct}/{idk_total}",
      "items": results,
  }


def main():
  if not os.path.exists(GOLDEN_FILE):
    print("ملف golden_dataset.json غير موجود.")
    return

  records = load_store()
  with open(GOLDEN_FILE, "r", encoding="utf-8") as f:
    dataset = json.load(f)

  v1 = run_version(records, dataset, top_k=2, min_overlap=1)
  v2 = run_version(records, dataset, top_k=4, min_overlap=2)

  report = {"v1_top2": v1, "v2_top4": v2}
  with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
    json.dump(report, f, ensure_ascii=False, indent=2)

  print("=== ملخص مقارنة النسختين ===")
  print(
      f"v1 (top_k=2, overlap=1) -> Hit Rate: {v1['hit_rate_percent']}% ({v1['hits']}) | I don't know: {v1['idk_accuracy_percent']}% ({v1['idk_correct']})"
  )
  print(
      f"v2 (top_k=4, overlap=2) -> Hit Rate: {v2['hit_rate_percent']}% ({v2['hits']}) | I don't know: {v2['idk_accuracy_percent']}% ({v2['idk_correct']})"
  )
  print(
      f"\nتم حفظ تفاصيل الـ 20 سؤال في {OUTPUT_FILE} لتقييم الإجابات."
  )


if __name__ == "__main__":
  main()