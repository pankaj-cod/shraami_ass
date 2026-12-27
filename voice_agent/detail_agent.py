"""Agent 2: collect problem, landmark and time slot, one question per graph step."""
from langgraph.runtime import Runtime

from . import config, postgres, rag
from .state import CallContext, CallState, Speaker, handoff
from .understand import understand

FIELDS = ("problem", "landmark", "slot")


def next_field(state: CallState) -> str | None:
    """The next detail to ask for, or None when finished."""
    if state["choice"] not in ("confirm", "reschedule") or any(h["blocks_visit"] for h in state.get("handoffs", [])):
        return None
    details, asks = state.get("details", {}), state.get("asks", {})
    order = ("slot", "problem", "landmark") if state.get("next_prompt") else FIELDS  # settle the time first if it is in doubt
    return next((f for f in order if not details.get(f) and asks.get(f, 0) < config.MAX_ASKS), None)


def _open_slots(visit: dict, slots: dict, include_own: bool) -> list[str]:
    free = {slot for slot, _ in postgres.open_places()}
    if include_own:
        free.add(visit["slot"])
    return [s for s in slots if s in free]


def _ask(field: str, state: CallState, speaker: Speaker) -> None:
    visit, slots = state["visit"], speaker.slots
    if field != "slot":
        speaker.say(f"ask_{field}", appliance=visit["appliance"])
        return
    prompt = state.get("next_prompt") or ("ask_slot_confirm" if state["choice"] == "confirm" else "ask_slot_change")
    options = _open_slots(visit, slots, include_own=prompt == "slot_vague")
    speaker.say(prompt, slot=speaker.time(state.get("details", {}).get("wanted") or visit["slot"]),
                open=", ".join(speaker.time(s) for s in options))


def detail_agent(state: CallState, runtime: Runtime[CallContext]) -> dict:
    visit, slots = state["visit"], runtime.context.slots
    speaker = Speaker(runtime.context, visit)
    field = next_field(state)
    details, asks = dict(state.get("details", {})), dict(state.get("asks", {}))
    update = {"details": details, "asks": asks, "question": None, "next_prompt": None, "handoffs": [], "extracted": []}

    _ask(field, state, speaker)
    asks[field] = asks.get(field, 0) + 1
    heard = speaker.listen("reply")
    if heard is None:
        update["next_prompt"] = state.get("next_prompt")
    else:
        reply, source = understand(heard, field, visit["slot"])
        update["extracted"] = [{"asked": field, "heard": heard, "read_by": source, "json": reply.model_dump()}]
        _apply(reply, heard, field, state, update, speaker)

    # A detail we could not get after MAX_ASKS goes to a person. No time slot means the visit cannot go ahead.
    still_open = {**state, **update, "handoffs": state.get("handoffs", []) + update["handoffs"]}
    if still_open["choice"] in ("confirm", "reschedule") and not update["question"]:
        if not details.get(field) and asks[field] >= config.MAX_ASKS and not update["handoffs"]:
            said = f": last reply was \"{heard}\"" if heard else ": customer went silent"
            update["handoffs"] = [handoff(f"unclear_{field}", f"Could not get a clear {field}{said}", 2 if field == "slot" else 3, field == "slot")]
    return {**update, "turns": speaker.turns}


def _apply(reply, heard: str, field: str, state: CallState, update: dict, speaker: Speaker) -> None:
    """Turn one understood reply into state changes."""
    visit, slots, details = state["visit"], speaker.slots, update["details"]

    if reply.urgent:
        details["problem"] = heard
        speaker.say("safety")
        update["handoffs"] = [handoff("urgent_safety", f"Customer reported danger: \"{heard}\"", 1, True)]
    elif reply.intent == "do_not_call":
        postgres.mark_do_not_call(visit["customer_id"])
        speaker.say("do_not_call")
        update["choice"] = "do_not_call"
        update["handoffs"] = [handoff("do_not_call", "Customer opted out of calls; settle the visit without phoning", 2, True)]
    elif reply.intent == "cancel":
        speaker.say("cancel")
        update["choice"] = "cancel"
    elif reply.intent == "other_day" or (reply.intent == "not_home" and state.get("next_prompt") == "ask_slot_change"):
        update["choice"] = "new_date"
        update["handoffs"] = [handoff("needs_new_date", f"Not available tomorrow: \"{heard}\"", 2, False)]
    elif reply.intent == "not_home":
        # The words overrule the key: pressing 1 no longer counts as a confirmation.
        speaker.say("not_home")
        update["choice"], update["next_prompt"] = "reschedule", "ask_slot_change"
    elif reply.intent == "question":
        update["question"] = reply.question
        update["asks"][field] -= 1  # answering a question is not a failed attempt
        if field == "slot":
            update["next_prompt"] = state.get("next_prompt")
    elif field == "slot":
        wanted = reply.preferred_slot
        if wanted is None:
            update["next_prompt"] = "slot_vague"
        elif wanted in _open_slots(visit, slots, include_own=True):
            details["slot"] = wanted
        else:
            details["wanted"], update["next_prompt"] = wanted, "slot_full"
    else:
        value = reply.appliance_problem if field == "problem" else reply.landmark
        if value:
            details[field] = value
        else:
            speaker.say("sorry_repeat")


def faq_agent(state: CallState, runtime: Runtime[CallContext]) -> dict:
    """RAG step: answer from the knowledge base or admit we do not know."""
    speaker = Speaker(runtime.context, state["visit"])
    try:
        reply, evidence = rag.answer(state["question"], state["visit"]["language"])
    except Exception as error:
        if config.strict():
            raise
        reply, evidence = None, {"question": state["question"], "error": repr(error)}  # broken FAQ = "I do not know"
    update = {"question": None, "extracted": [{"asked": "faq", "read_by": "rag", "json": evidence}]}
    if reply:
        speaker.raw(reply)
    else:
        speaker.say("no_answer_known")
        update["handoffs"] = [handoff("unknown_question", f"Not in the FAQ: \"{state['question']}\"", 3, False)]
    return {**update, "turns": speaker.turns}


def after_detail(state: CallState) -> str:
    if state.get("question"):
        return "faq_agent"
    return "detail_agent" if next_field(state) else "decision_agent"
