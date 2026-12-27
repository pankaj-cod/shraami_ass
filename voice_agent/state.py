"""The state that flows through the LangGraph call graph."""
import operator
from dataclasses import dataclass
from typing import Annotated, Optional, TypedDict

from .channels import Channel
from .messages import SLOT_HINDI, text


class Handoff(TypedDict):
    code: str
    reason: str
    priority: int    # 1 urgent, 2 the visit is stuck without a person, 3 call back when convenient
    blocks_visit: bool


class CallState(TypedDict, total=False):
    visit: dict                                     # id, name, language, appliance, slot ...
    attempt: int                                    # dial / keypad prompts so far
    choice: Optional[str]                           # confirm, cancel, reschedule, no_answer, wrong_key, do_not_call, urgent, new_date
    details: dict                                   # problem, landmark, slot
    asks: dict                                      # how often each detail was asked
    next_prompt: Optional[str]                      # a special wording for the next slot question
    question: Optional[str]                         # waiting for the FAQ agent
    turns: Annotated[list[dict], operator.add]      # transcript; nodes append
    extracted: Annotated[list[dict], operator.add]  # JSON per reply; nodes append
    handoffs: Annotated[list[Handoff], operator.add]
    action: str
    reason: str


@dataclass
class CallContext:
    """Things a node needs that are not data: kept out of the state and out of the traces."""
    channel: Channel
    slots: dict[str, str]


def handoff(code: str, reason: str, priority: int, blocks_visit: bool) -> Handoff:
    return Handoff(code=code, reason=reason, priority=priority, blocks_visit=blocks_visit)


class Speaker:
    """Speaks and listens on the channel while recording the transcript."""

    def __init__(self, context: CallContext, visit: dict):
        self.channel, self.visit, self.slots = context.channel, visit, context.slots
        self.turns: list[dict] = []

    def time(self, slot: str) -> str:
        """The slot's name in the customer's language."""
        return SLOT_HINDI[slot] if self.visit["language"] == "hi" else self.slots[slot]

    def say(self, key: str, **values) -> None:
        self.raw(text(key, self.visit["language"], **values))

    def raw(self, line: str) -> None:
        self.turns.append({"who": "agent", "text": line})
        self.channel.say(line)

    def listen(self, kind: str) -> Optional[str]:
        heard = self.channel.listen(kind)
        self.turns.append({"who": "customer", "text": heard if heard is not None else "(silence)"})
        return heard
