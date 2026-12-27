"""Plain-code checks on what the customer said.

Anything where a wrong guess is dangerous or costly (safety, do-not-call, cancelling,
the booked time) is decided here and not by the language model.
"""
import re
from typing import Optional

from .schemas import SLOT_IDS, CustomerReply

DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")


def _rx(*parts: str) -> re.Pattern:
    return re.compile("|".join(parts), re.I)


SAFETY = _rx(r"\bburn(ing|t)?\b", r"\bsmok(e|ing)\b", r"\bspark", r"\bshock", r"\bfire\b(?! (station|brigade))", r"gas (leak|smell)", r"smell of gas",
             r"\bjal(ne|ti|raha|rahi)\b", r"\bdhu+a+n?\b", r"\bcurrent (lag|maar)", "जलने", "जल रह", "धु[आएँं]", "धुंआ", "करंट", "चिंगारी", "आग(?!े)", "गैस लीक")
# "Do not call me before 5" is a time preference, not an opt-out, hence the lookahead.
DO_NOT_CALL = _rx(r"\b(do not|don'?t|never|stop) (ever )?(call|phone|ring)(ing)?\b(?!.*\b(before|after|until|till)\b)",
                  r"\b(call|phone) mat\b", "(कॉल|फोन|फ़ोन) मत")
CANCEL = _rx(r"(?<!not )(?<!n't )\bcancel\b", "रद्द", r"\bnahi chahiye\b", "नहीं चाहिए")
NOT_HOME = _rx(r"\bnot (be )?(at )?(home|available)\b", r"\bwon'?t be (at )?(home|available|there)\b", r"\bout of (town|station)\b",
               r"\bghar (par|pe|pr) nahi", "घर (पर|पे) नहीं")
OTHER_DAY = _rx(r"\bday after\b", r"\bnext week\b", r"\b(another|other|different) day\b", r"\b(mon|tues|wednes|thurs|fri|satur|sun)day\b(?! (market|bazaa?r))",
                r"\baway all day\b", r"\ball day tomorrow\b", r"\bparso", r"\bkisi aur din\b", "परसों", "किसी और दिन", "अगले हफ्ते")
QUESTION = _rx(r"\?", r"^(how|what|when|why|which|is|are|do|does|can|will)\b", r"\b(kya|kitna|kitne|kitni|kab)\b", "क्या", "कितन", "कब")
YES = _rx(r"^\W*(yes|yeah|yep|ok|okay|fine|sure|haan?|ji|theek|thik)\b", r"\bsame time\b", r"\bthat works\b", "^(हाँ|हां|जी|ठीक)")
HEDGE = _rx(r"\bmaybe\b", r"\bperhaps\b", r"\bsome ?time\b", r"\bany ?time\b", r"\bwhenever\b", r"\bnot sure\b", r"\bshayad\b", r"\bkabhi bhi\b",
            "शायद", "कभी भी", "पता नहीं")
BUT = _rx(r"\bbut\b", r"\blekin\b", "लेकिन")
NEGATED = _rx(r"\bnot\b", r"n't\b", r"\bexcept\b", r"\bnahi\b", "नहीं")


def _to_24h(hour: int) -> int:
    return hour + 12 if 1 <= hour <= 6 else hour


def _window(text: str) -> Optional[tuple[int, int]]:
    """Return the (start, end) hours the customer mentioned, on a 24 hour clock."""
    unit = r"\s*(?:am|pm|baje|बजे|o'?clock)?\s*"
    if m := re.search(rf"\b(\d{{1,2}}){unit}(?:-|–|to|and|se|से|till|until)\s*(\d{{1,2}})\b", text, re.I):
        return _to_24h(int(m[1])), _to_24h(int(m[2]))
    if m := re.search(r"\b(\d{1,2})\s*(?:am\b|pm\b|baje|बजे|o'?clock)", text, re.I) or re.search(r"\b(?:after|before|at|by)\s+(\d{1,2})\b", text, re.I):
        hour = _to_24h(int(m[1]))
        if re.search(r"\bafter\b|ke baad|के बाद", text, re.I):
            return hour, 18
        if re.search(r"\bbefore\b|\bby\b|se pehle|से पहले", text, re.I):
            return 9, hour
        return hour, hour + 1
    if re.search(r"evening|sha+m|शाम", text, re.I):
        return 16, 18
    if re.search(r"after ?noon|after lunch|dopa?har|दोपहर|lunch ke baad|लंच के बाद", text, re.I):
        return 14, 18
    if re.search(r"morning|subah|सुबह", text, re.I):
        return 9, 13
    return None


def parse_slot(text: str) -> tuple[list[str], str]:
    """Map a reply to candidate slots and a certainty of 'exact', 'vague' or 'none'."""
    text = text.translate(DIGITS)
    window = _window(text)
    hedged = bool(HEDGE.search(text))
    if window is None:
        return [], "vague" if hedged else "none"
    start, end = window
    spans = {s: (int(s[:2]), int(s[3:])) for s in SLOT_IDS}
    slots = [s for s, (a, b) in spans.items() if start <= a and b <= end]
    if not slots:  # narrower than a slot, e.g. "at 3 pm"
        slots = [s for s, (a, b) in spans.items() if a <= start < b]
    if not slots:  # a time we do not work, e.g. "8 pm"
        return [], "vague"
    exact = len(slots) == 1 and not hedged and not NEGATED.search(text)
    return slots, "exact" if exact else "vague"


def guess_language(text: str) -> str:
    if re.search(r"[\u0900-\u097F]", text):
        return "hi"
    return "hinglish" if re.search(r"\b(hai|nahi|baje|ke|ka|ki|mein|kar|raha|rahi|aa|haan|theek)\b", text, re.I) else "en"


def quick_read(text: str, asked: str, current_slot: str) -> Optional[CustomerReply]:
    """Understand a reply without the model, or return None when the model is needed."""
    def reply(intent: str, **fields) -> CustomerReply:
        return CustomerReply(language=guess_language(text), intent=intent, **fields)

    if SAFETY.search(text):  # always first: nothing outranks danger
        return reply("give_details", urgent=True, appliance_problem=text)
    if DO_NOT_CALL.search(text):
        return reply("do_not_call")
    if CANCEL.search(text) and not QUESTION.search(text):
        return reply("cancel")
    if OTHER_DAY.search(text):
        return reply("other_day")
    if NOT_HOME.search(text):
        return reply("not_home")
    if asked == "slot":
        slots, certainty = parse_slot(text)
        if certainty == "exact":
            return reply("give_details", preferred_slot=slots[0], slot_certainty="exact")
        if certainty == "vague":
            return reply("unclear", slot_certainty="vague")
        if YES.search(text) and not NEGATED.search(text) and not BUT.search(text):
            return reply("give_details", preferred_slot=current_slot, slot_certainty="exact")
    return None


def check_model(reply: CustomerReply, text: str, asked: str) -> CustomerReply:
    """Remove anything the model claimed that the words do not support."""
    # Only read a time when we asked for one: "near sector 4 to 5" is an address.
    slots, certainty = parse_slot(text) if asked == "slot" else ([], "none")
    reply.preferred_slot = slots[0] if certainty == "exact" else None
    reply.slot_certainty = certainty
    is_question = bool(QUESTION.search(text))
    if is_question and not (reply.appliance_problem or reply.landmark or reply.preferred_slot):
        reply.intent = "question"
    if reply.intent == "question" and is_question:
        reply.question = reply.question or text
    else:
        reply.question = None
        if reply.intent != "give_details":
            # quick_read already caught every cancel / not-home phrase we trust,
            # so a model-only claim must never cost somebody their visit.
            found = reply.appliance_problem or reply.landmark or reply.preferred_slot
            reply.intent = "give_details" if found else "unclear"
    return reply
