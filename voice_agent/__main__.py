"""Command line.

python -m voice_agent day              reset mock data, call all 10 customers, build the schedule
python -m voice_agent call 5           reset, then YOU play customer 5 in the terminal
python -m voice_agent call 5 --voice   same, with the agent's lines spoken aloud (macOS)
python -m voice_agent show             print tomorrow's schedule and the human queue
"""
import argparse
import json

from . import config, mongo, postgres
from .channels import ConsoleCustomer, ScriptedCustomer
from .graph import build_day_graph, call_customer


def print_result(result: dict, title: str = "") -> None:
    visit = result["visit"]
    print(f"\n=== Visit {visit['id']} {visit['name']}{': ' + title if title else ''}")
    for turn in result["turns"]:
        print(f"  {turn['who'].upper():8} {turn['text']}")
    print(f"  JSON     {json.dumps(result.get('details', {}), ensure_ascii=False)}")
    print(f"  DECISION {result['action']}: {result['reason']}")
    for h in result.get("handoffs", []):
        print(f"  HUMAN    P{h['priority']} {h['code']}: {h['reason']}")


def show() -> None:
    print("\nTOMORROW'S SCHEDULE (PostgreSQL)")
    for r in postgres.schedule_by_technician():
        print(f"  {r['technician']:7} {r['slot']}  {r['customer']:7} {r['appliance']:16} {r['status']:18} {r['reason']}")
    print("\nSENT TO A HUMAN (MongoDB)")
    for c in mongo.human_cases():
        print(f"  P{c['priority']} visit {c['visit_id']:<2} {c['customer']:7} " + "; ".join(h["reason"] for h in c["handoffs"]))


def run_day() -> dict:
    scenarios = json.loads((config.ROOT / "data" / "scenarios.json").read_text(encoding="utf-8"))
    postgres.reset()
    mongo.reset()

    def channel_for(visit: dict) -> ScriptedCustomer:
        s = scenarios[str(visit["id"])]
        return ScriptedCustomer(s["calls"], s["replies"])

    graph = build_day_graph(channel_for, lambda r: print_result(r, scenarios[str(r["visit"]["id"])]["title"]))
    final = graph.invoke({"to_call": postgres.tomorrows_visits()}, config={"recursion_limit": 60})
    print("\nWAITING LIST")
    for d in final["waiting_list"]:
        print(f"  {d['customer']:7} {d['action']:18} {d['reason']}")
    show()
    return final


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("day")
    sub.add_parser("show")
    call = sub.add_parser("call")
    call.add_argument("visit_id", type=int, choices=range(1, 11))
    call.add_argument("--voice", action="store_true")
    args = parser.parse_args()

    if args.command == "day":
        run_day()
    elif args.command == "show":
        show()
    else:
        postgres.reset()
        mongo.reset()
        visit = next(v for v in postgres.tomorrows_visits() if v["id"] == args.visit_id)
        result = call_customer(visit, ConsoleCustomer(visit["language"], args.voice), postgres.slot_labels())
        print(f"\n  JSON     {json.dumps(result.get('details', {}), ensure_ascii=False)}")
        print(f"  DECISION {result['action']}: {result['reason']}")
        show()


if __name__ == "__main__":
    main()
