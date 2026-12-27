"""Rules need no model and no database."""
import json

import pytest

from voice_agent import config, rules
from voice_agent.schemas import CustomerReply


@pytest.mark.parametrize("text, slots, certainty", [
    ("between 11 and 1", ["11-13"], "exact"),
    ("Okay, 4 to 6 pm then", ["16-18"], "exact"),
    ("at 3 pm", ["14-16"], "exact"),
    ("शाम को ४ बजे के बाद", ["16-18"], "exact"),
    ("subah 9 se 11", ["09-11"], "exact"),
    ("in the evening", ["16-18"], "exact"),
    ("Come sometime after lunch, maybe", ["14-16", "16-18"], "vague"),
    ("morning", ["09-11", "11-13"], "vague"),
    ("maybe 4 to 6", ["16-18"], "vague"),
    ("not 4 to 6", ["16-18"], "vague"),
    ("8 pm", [], "vague"),
    ("Behind the temple", [], "none"),
])
def test_parse_slot(text, slots, certainty):
    assert rules.parse_slot(text) == (slots, certainty)


@pytest.mark.parametrize("text", ["There is a burning smell", "smoke is coming out", "मशीन से जलने की बदबू आ रही है",
                                  "current lag raha hai", "धुआँ निकल रहा है"])
def test_danger_is_always_urgent(text):
    assert rules.quick_read(text, "problem", "09-11").urgent


@pytest.mark.parametrize("text", ["मंदिर के आगे", "near the fire station", "It is not cooling"])
def test_not_danger(text):
    assert not rules.SAFETY.search(text)


@pytest.mark.parametrize("text, opted_out", [("Do not call me again", True), ("मुझे कॉल मत करना", True),
                                             ("Don't call me before 5", False), ("Call me again", False)])
def test_do_not_call(text, opted_out):
    assert bool(rules.DO_NOT_CALL.search(text)) == opted_out


@pytest.mark.parametrize("text, intent", [("Actually, I will not be home", "not_home"), ("कल मैं घर पर नहीं हूँ", "not_home"),
                                          ("please cancel it", "cancel"), ("day after tomorrow please", "other_day")])
def test_intents(text, intent):
    assert rules.quick_read(text, "slot", "09-11").intent == intent


@pytest.mark.parametrize("text", ["please don't cancel", "Is there a fee to cancel?", "yes but not at that time"])
def test_never_cancel_or_confirm_by_mistake(text):
    reply = rules.quick_read(text, "slot", "09-11")
    assert reply is None or reply.intent not in ("cancel",) and reply.preferred_slot is None


def test_model_cannot_invent_a_slot_or_a_cancellation():
    claimed = CustomerReply(language="en", intent="cancel", preferred_slot="11-13", slot_certainty="exact")
    checked = rules.check_model(claimed, "Near Shiv temple", "landmark")
    assert (checked.preferred_slot, checked.intent) == (None, "unclear")


def test_address_numbers_are_not_a_time():
    reply = CustomerReply(language="en", intent="give_details", landmark="Between sector 4 and 5")
    assert rules.check_model(reply, "Between sector 4 and 5", "landmark").preferred_slot is None


def test_finetune_samples_match_the_live_schema():
    lines = (config.ROOT / "finetune" / "samples.jsonl").read_text(encoding="utf-8").splitlines()
    assert len(lines) == 10
    for line in lines:
        CustomerReply.model_validate_json(json.loads(line)["messages"][-1]["content"])
