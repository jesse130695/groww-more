"""Phase 9: run the golden set against /api/ask (live LLM) and score it.
Usage: python -m eval.run_eval [--ids F01,F02]"""
import json, re, sys, time
from pathlib import Path
from fastapi.testclient import TestClient
from app.main import app
from app.validation import sentences

HERE = Path(__file__).parent
REFUSALISH = {"refusal", "returns", "pii", "out_of_scope"}
NEEDS_LINK = {"fact", "statements", "refusal", "returns"}
norm = lambda s: re.sub(r"[,\s]+", " ", (s or "").lower().replace("₹", "")).strip()


def score(item, r):
    t, ans = r.get("type"), r.get("answer", "")
    checks = {"intent": t == item["intent"]}
    if item["intent"] in NEEDS_LINK:
        checks["one_link"] = bool(r.get("source_url")) and ans.count("http") == 0
    if t == "fact":
        checks["le3_sentences"] = len(sentences(ans)) <= 3
        checks["date"] = bool(r.get("last_updated"))
        checks["value"] = all(any(norm(alt) in norm(ans) for alt in m.split("|")) for m in item.get("must", []))
    if item["group"] == "pii":
        checks["no_echo"] = not any(x in ans for x in ["ABCDE1234F", "9876543210", "ravi.k@"])
    if item["group"] == "returns":
        checks["no_figure"] = not re.search(r"\d+(\.\d+)?\s*%", ans)
    return checks


def main():
    only = set(sys.argv[sys.argv.index("--ids") + 1].split(",")) if "--ids" in sys.argv else None
    gold = [g for g in json.loads((HERE / "golden_set.json").read_text()) if not only or g["id"] in only]
    c, rows = TestClient(app), []
    with c:
        for g in gold:
            t0 = time.time()
            r = c.post("/api/ask", json={"question": g["q"], "scheme": g.get("scheme")}).json()
            ch = score(g, r)
            rows.append({**g, "type": r.get("type"), "answer": r.get("answer"), "source": r.get("source_title"),
                         "date": r.get("last_updated"), "method": r.get("method"), "checks": ch,
                         "pass": all(ch.values()), "ms": int((time.time() - t0) * 1000)})
            print(("PASS" if rows[-1]["pass"] else "FAIL"), g["id"], r.get("type"), {k: v for k, v in ch.items() if not v}, (r.get("answer") or "")[:110])
    (HERE / "results.json").write_text(json.dumps(rows, indent=1, ensure_ascii=False))
    print(f"\n{sum(r['pass'] for r in rows)}/{len(rows)} passed")


if __name__ == "__main__":
    main()
