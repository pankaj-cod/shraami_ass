"""Whole calls through the real graph and databases, with the model and FAQ replaced by stubs.

This tests our logic fast and repeatably. The real model is exercised by `python -m voice_agent day`.
"""
import json
from concurrent.futures import ThreadPoolExecutor

import psycopg
import pytest

from voice_agent import config, detail_agent, mongo, postgres, understand
from voice_agent.channels import ScriptedCustomer
from voice_agent.decision_agent import fill_from_waiting_list
from voice_agent.graph import build_day_graph, call_customer

SCENARIOS = json.loads((config.ROOT / "data" / "scenarios.json").read_text(encoding="utf-8"))


@pytest.fixture(autouse=True)
def no_model(monkeypatch, fresh):
    def down():
        raise ConnectionError("model is down")
    monkeypatch.setattr(understand, "chat_model", down)  # forces the fallback path
    monkeypatch.setattr(detail_agent.rag, "answer",
                        lambda q, lang: (("30 days", {}) if "वारंटी" in q else (None, {"question": q})))


def play(visit_id, calls=None, replies=None):
    s = SCENARIOS[str(visit_id)]
    visit = next(v for v in postgres.tomorrows_visits() if v["id"] == visit_id)
    channel = ScriptedCustomer(calls if calls is not None else s["calls"], replies if replies is not None else s["replies"])
    return call_customer(visit, channel, postgres.slot_labels())


def slot_of(visit_id):
    with postgres.connect() as db:
        row = db.execute("SELECT slot_id FROM schedule WHERE visit_id=%s", (visit_id,)).fetchone()
    return row and row["slot_id"]


def outcomes(visit_id):
    with postgres.connect() as db:
        return [r["outcome"] for r in db.execute("SELECT outcome FROM call_responses WHERE visit_id=%s ORDER BY id", (visit_id,))]


@pytest.mark.parametrize("visit_id, action, slot, human", [
    (1, "confirmed", "11-13", None),                  # case 1: wrong key, then recovers
    (2, "on_hold", "09-11", "no_answer"),             # case 2
    (3, "needs_new_date", None, "needs_new_date"),    # case 3: words overrule the key
    (4, "on_hold", "11-13", "unclear_slot"),          # case 4
    (5, "moved", "16-18", None),                      # case 5
    (6, "on_hold", "14-16", "urgent_safety"),         # case 6
    (7, "confirmed", "11-13", "unknown_question"),    # case 7: visit still goes ahead
    (8, "on_hold", "14-16", "do_not_call"),           # case 8
    (9, "confirmed", "14-16", None),
    (10, "cancelled", None, None),
])
def test_scenarios(visit_id, action, slot, human):
    result = play(visit_id)
    assert (result["action"], slot_of(visit_id)) == (action, slot)
    assert [h["code"] for h in result.get("handoffs", [])] == ([human] if human else [])
    assert [c["visit_id"] for c in mongo.human_cases()] == ([visit_id] if human else [])
    assert mongo.db().calls.count_documents({"visit_id": visit_id}) == 1


def test_hindi_customer_hears_hindi_times():
    spoken = " ".join(t["text"] for t in play(9)["turns"] if t["who"] == "agent")
    assert "दोपहर 2 से 4 बजे" in spoken and " pm" not in spoken


def test_every_key_press_is_saved():
    play(1)
    play(2)
    assert outcomes(1) == ["wrong_key", "confirm"]
    assert outcomes(2) == ["no_answer", "no_answer"]


def test_three_wrong_keys_go_to_a_human():
    result = play(1, calls=["7", "8", "9"], replies=[])
    assert result["action"] == "on_hold" and result["handoffs"][0]["code"] == "wrong_key"


def test_do_not_call_blocks_future_calls():
    play(8)
    assert 8 not in [v["id"] for v in postgres.tomorrows_visits()]


def test_do_not_call_in_the_middle_of_the_details():
    assert play(1, ["1"], ["Do not call me again"])["action"] == "on_hold"
    assert 1 not in [v["id"] for v in postgres.tomorrows_visits()]


def test_hang_up_after_confirming_goes_to_a_human():
    result = play(1, ["1"], [])
    assert result["action"] == "on_hold" and "unclear_slot" in [h["code"] for h in result["handoffs"]]


def test_not_home_can_still_pick_another_time_tomorrow():
    result = play(3, ["1"], ["Actually, I will not be home", "4 to 6 pm", "Not heating", "Near the park"])
    assert (result["action"], slot_of(3)) == ("moved", "16-18")
    assert result["details"]["problem"] == "Not heating"


def test_one_crashed_call_does_not_stop_the_day():
    class Broken:
        def say(self, text): raise RuntimeError("line dropped")
        def listen(self, kind): return None

    def channel_for(visit):
        s = SCENARIOS[str(visit["id"])]
        return Broken() if visit["id"] == 1 else ScriptedCustomer(s["calls"], s["replies"])

    final = build_day_graph(channel_for).invoke({"to_call": postgres.tomorrows_visits()}, config={"recursion_limit": 60})
    assert len(final["results"]) == 10
    assert final["results"][0]["handoffs"][0]["code"] == "system_error"


def test_broken_faq_means_we_do_not_know(monkeypatch):
    def broken(question, language): raise ConnectionError("no embeddings")
    monkeypatch.setattr(detail_agent.rag, "answer", broken)
    assert [h["code"] for h in play(7)["handoffs"]] == ["unknown_question"]


def test_waiting_list_fills_freed_slots():
    for visit_id in (3, 5, 10):
        play(visit_id)
    got = {d["customer"]: d["action"] for d in fill_from_waiting_list(postgres.slot_labels())}
    assert got == {"Kavya": "from_waiting_list", "Lalit": "still_waiting", "Meena": "from_waiting_list", "Nitin": "from_waiting_list"}


def test_database_rejects_a_double_booking():
    with pytest.raises(psycopg.errors.UniqueViolation), postgres.connect() as db:
        db.execute("INSERT INTO schedule (visit_date, slot_id, technician_id, waiting_id) VALUES (CURRENT_DATE+1, '09-11', 1, 1)")


def test_twenty_writers_race_for_one_slot():
    def grab(i):
        return postgres.schedule_waiting(1 + i % 4, "16-18", 2, "race")
    with ThreadPoolExecutor(20) as pool:
        assert sum(pool.map(grab, range(20))) == 1


def test_losing_a_race_keeps_the_original_slot():
    # Three customers want the two places open at 4 to 6 pm.
    moved = [postgres.move_visit(v, "16-18", "race", None, None) for v in (1, 2, 3)]
    assert sum(m is not None for m in moved) == 2 and slot_of(3) == "09-11"
