"""The JSON format every customer reply is turned into."""
from typing import Literal, Optional

from pydantic import BaseModel, Field

SlotId = Literal["09-11", "11-13", "14-16", "16-18"]
SLOT_IDS: tuple[str, ...] = ("09-11", "11-13", "14-16", "16-18")


class CustomerReply(BaseModel):
    """What one customer reply means. Null means the customer did not say it."""

    language: Literal["en", "hi", "hinglish"] = Field(description="Language of the reply; hinglish is Hindi in Latin letters")
    intent: Literal["give_details", "cancel", "not_home", "other_day", "question", "do_not_call", "unclear"]
    appliance_problem: Optional[str] = Field(None, description="Fault with the appliance, in short English")
    landmark: Optional[str] = Field(None, description="Place near the home, in English letters")
    preferred_slot: Optional[SlotId] = Field(None, description="Only when the customer names a clear time")
    slot_certainty: Literal["exact", "vague", "none"] = "none"
    urgent: bool = Field(False, description="True for danger: burning, smoke, sparks, shock, gas")
    question: Optional[str] = Field(None, description="The customer's question, in English")


class FaqChoice(BaseModel):
    """Which FAQ entry, if any, answers the question."""

    reason: str = Field(description="One short sentence: does an entry directly answer the exact question?")
    entry_id: Optional[str] = Field(None, description="id of the entry that directly answers, or null")
