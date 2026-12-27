"""Agent 3: decide what happens to each visit, then fill freed slots from the waiting list.

Decisions are plain code on purpose. The same call always gives the same schedule, and the
one-line reason is the rule that fired, not a story written afterwards.
"""
from langgraph.runtime import Runtime

from . import mongo, postgres
from .state import CallContext, CallState, Speaker, handoff


def decision_agent(state: CallState, runtime: Runtime[CallContext]) -> dict:
    visit, details, slots = state["visit"], state.get("details", {}), runtime.context.slots
    speaker = Speaker(runtime.context, visit)
    problem, landmark, slot = details.get("problem"), details.get("landmark"), details.get("slot")
    blocking = [h for h in state.get("handoffs", []) if h["blocks_visit"]]
    new_handoffs = []

    if blocking:
        action, reason = "on_hold", f"Slot kept but not dispatched: {blocking[0]['reason']}"
        postgres.set_visit(visit["id"], "on_hold", reason, problem, landmark)
        if state["choice"] in ("confirm", "reschedule") and blocking[0]["code"] != "urgent_safety":
            speaker.say("done_hold")
    elif state["choice"] == "cancel":
        action, reason = "cancelled", f"Customer cancelled, so {slots[visit['slot']]} is free for the waiting list"
        postgres.release_visit(visit["id"], "cancelled")
    elif state["choice"] == "new_date":
        action, reason = "needs_new_date", f"Customer is away tomorrow, so {slots[visit['slot']]} is free for the waiting list"
        postgres.release_visit(visit["id"], "needs_new_date")
        speaker.say("done_new_date")
    elif slot == visit["slot"]:
        action, reason = "confirmed", "Customer confirmed the original time"
        postgres.set_visit(visit["id"], "confirmed", reason, problem, landmark)
        speaker.say("done_confirmed", slot=speaker.time(slot))
    else:
        reason = f"Customer asked to move from {slots[visit['slot']]} to {slots[slot]}, which had a free technician"
        if details.get("wanted"):
            reason = f"{slots[details['wanted']]} was full, so customer chose {slots[slot]} instead"
        action = "moved"
        if postgres.move_visit(visit["id"], slot, reason, problem, landmark):
            speaker.say("done_confirmed", slot=speaker.time(slot))
        else:  # somebody took the last place between the question and now
            action, reason = "on_hold", f"{slots[slot]} filled up during the call; original slot kept"
            new_handoffs = [handoff("slot_race", reason, 2, True)]
            postgres.set_visit(visit["id"], "on_hold", reason, problem, landmark)
            speaker.say("done_hold")
    return {"action": action, "reason": reason, "handoffs": new_handoffs, "turns": speaker.turns}


def after_decision(state: CallState) -> str:
    return "human_handoff" if state.get("handoffs") else "save_call"


def human_handoff(state: CallState) -> dict:
    """Put the case in the human queue. The phone call never waits for a person."""
    _log(state, sent_to_human=True)
    return {}


def save_call(state: CallState) -> dict:
    _log(state, sent_to_human=False)
    return {}


def _log(state: CallState, sent_to_human: bool) -> None:
    visit = state["visit"]
    handoffs = state.get("handoffs", [])
    mongo.save_call({"visit_id": visit["id"], "customer": visit["name"], "language": visit["language"],
                     "transcript": state["turns"], "extracted": state.get("extracted", []), "details": state.get("details", {})})
    mongo.save_decision({"agent": "decision_agent", "visit_id": visit["id"], "customer": visit["name"], "action": state["action"],
                         "reason": state["reason"], "sent_to_human": sent_to_human,
                         "priority": min((h["priority"] for h in handoffs), default=None), "handoffs": handoffs})


def hold_after_crash(visit: dict, error: Exception) -> dict:
    """Our own failure is also a reason to involve a person: keep the slot and say so."""
    reason = f"System error during the call: {type(error).__name__}"
    postgres.set_visit(visit["id"], "on_hold", reason)
    state = {"visit": visit, "turns": [], "action": "on_hold", "reason": reason,
             "handoffs": [handoff("system_error", reason, 2, True)]}
    _log(state, sent_to_human=True)
    return state


def fill_from_waiting_list(slots: dict[str, str]) -> list[dict]:
    """Longest-waiting customer first; each gets their most preferred open slot."""
    decisions = []
    for person in postgres.waiting_customers():
        action, reason = "still_waiting", f"No free technician in {' or '.join(slots[s] for s in person['preferred_slots'])}"
        for wanted in person["preferred_slots"]:
            place = next((p for p in postgres.open_places() if p[0] == wanted), None)
            why = f"Longest-waiting customer who can take the open {slots[wanted]} slot"
            if place and postgres.schedule_waiting(person["id"], *place, why):
                action, reason = "from_waiting_list", why
                break
        entry = {"agent": "decision_agent", "waiting_id": person["id"], "customer": person["name"], "action": action,
                 "reason": reason, "sent_to_human": False, "priority": None, "handoffs": []}
        mongo.save_decision(entry)
        decisions.append(entry)
    return decisions
