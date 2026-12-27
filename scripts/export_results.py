"""After `python -m voice_agent day`, write what is really in the databases to results/."""
import json

from voice_agent import config, mongo, postgres

OUT = config.ROOT / "results"


def table(rows: list[dict]) -> str:
    cols = list(rows[0])
    width = {c: max(len(c), *(len(str(r[c])) for r in rows)) for c in cols}
    line = lambda values: "  ".join(str(v).ljust(width[c]) for c, v in zip(cols, values)).rstrip()
    return "\n".join([line(cols), line("-" * width[c] for c in cols)] + [line(r.values()) for r in rows])


def main() -> None:
    scenarios = json.loads((config.ROOT / "data" / "scenarios.json").read_text(encoding="utf-8"))
    calls = {c["visit_id"]: c for c in mongo.db().calls.find({}, {"_id": 0, "at": 0})}
    logs = {d["visit_id"]: d for d in mongo.db().decision_logs.find({"visit_id": {"$exists": True}}, {"_id": 0, "at": 0})}

    with postgres.connect() as db:
        keys: dict[int, list[str]] = {}
        for r in db.execute("SELECT visit_id, raw_input, outcome FROM call_responses ORDER BY id"):
            keys.setdefault(r["visit_id"], []).append(f"{r['raw_input'] or 'no answer'} ({r['outcome']})")

    md = ["# Results for the 8 test cases", "", "Generated from the databases by `python -m scripts.export_results`.", ""]
    for visit_id, s in ((int(k), v) for k, v in scenarios.items() if k.isdigit()):
        log = logs[visit_id]
        md += [f"## {'Case ' + str(s['case']) if s['case'] else 'Extra'}: {s['title']}", "",
               f"- **Saved responses:** {', '.join(keys[visit_id])}",
               f"- **Decision:** `{log['action']}`. {log['reason']}",
               f"- **Sent to a human:** {'; '.join(h['reason'] + ' (priority ' + str(h['priority']) + ')' for h in log['handoffs']) or 'no'}", "",
               "```text", *(f"{t['who']:8} {t['text']}" for t in calls[visit_id]["transcript"]), "```", ""]
    (OUT / "test_cases.md").write_text("\n".join(md), encoding="utf-8")
    (OUT / "schedule_by_technician.txt").write_text(table(postgres.schedule_by_technician()) + "\n", encoding="utf-8")
    (OUT / "mongo_call_document.json").write_text(json.dumps(calls[9], ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (OUT / "mongo_human_cases.json").write_text(json.dumps(mongo.human_cases(), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("Wrote test_cases.md, schedule_by_technician.txt, mongo_call_document.json, mongo_human_cases.json")


if __name__ == "__main__":
    main()
