"""Agent 1: dial, play the menu, read one key press. Every attempt is saved."""
from langgraph.runtime import Runtime

from . import config, postgres, rules
from .state import CallContext, CallState, Speaker, handoff

KEYS = {"1": "confirm", "2": "cancel", "3": "reschedule"}


def calling_agent(state: CallState, runtime: Runtime[CallContext]) -> dict:
    """One prompt and one response. The graph loops back here to try again."""
    visit = state["visit"]
    speaker = Speaker(runtime.context, visit)
    attempt = state.get("attempt", 0) + 1

    if state.get("choice") == "wrong_key":
        speaker.say("wrong_key")
    speaker.say("menu", name=visit["name"], appliance=visit["appliance"], slot=speaker.time(visit["slot"]))
    heard = speaker.listen("call")

    if heard is None:
        choice = "no_answer"
    elif rules.SAFETY.search(heard):       # people talk over menus, so check speech too
        choice = "urgent"
    elif rules.DO_NOT_CALL.search(heard):
        choice = "do_not_call"
    else:
        choice = KEYS.get(heard.strip(), "wrong_key")
    postgres.save_call_response(visit["id"], attempt, heard, choice)

    update = {"attempt": attempt, "choice": choice, "handoffs": []}
    if choice in ("confirm", "cancel", "reschedule", "do_not_call"):
        speaker.say(choice)
    if choice == "urgent":
        speaker.say("safety")
        update["handoffs"] = [handoff("urgent_safety", f"Customer reported danger: \"{heard}\"", 1, True)]
    elif choice == "do_not_call":
        postgres.mark_do_not_call(visit["customer_id"])
        update["handoffs"] = [handoff("do_not_call", "Customer opted out of calls; settle the visit without phoning", 2, True)]
    elif choice == "no_answer" and attempt >= config.MAX_DIALS:
        update["handoffs"] = [handoff("no_answer", f"No answer after {attempt} calls", 2, True)]
    elif choice == "wrong_key" and attempt >= config.MAX_WRONG_KEYS:
        update["handoffs"] = [handoff("wrong_key", f"No valid key after {attempt} tries", 2, True)]
    return {**update, "turns": speaker.turns}


def after_call(state: CallState) -> str:
    if state["choice"] in ("confirm", "reschedule"):
        return "detail_agent"
    if state["choice"] in ("no_answer", "wrong_key") and not state["handoffs"]:
        return "calling_agent"
    return "decision_agent"
