"""How the agent talks to a customer. Swap this file for Twilio or Exotel to make real calls."""
import subprocess
import sys
from typing import Optional, Protocol


class Channel(Protocol):
    def say(self, text: str) -> None: ...
    def listen(self, kind: str) -> Optional[str]:
        """kind is 'call' (dial or keypad) or 'reply' (free speech). None means silence."""


class ScriptedCustomer:
    """Plays a customer from data/scenarios.json."""

    def __init__(self, calls: list, replies: list):
        self.inputs = {"call": list(calls), "reply": list(replies)}

    def say(self, text: str) -> None:
        pass

    def listen(self, kind: str) -> Optional[str]:
        queue = self.inputs[kind]
        return queue.pop(0) if queue else None


class ConsoleCustomer:
    """You are the customer. An empty line means silence. With voice=True macOS reads the agent aloud."""

    def __init__(self, language: str = "en", voice: bool = False):
        self.voice = ("Lekha" if language == "hi" else "Samantha") if voice and sys.platform == "darwin" else None

    def say(self, text: str) -> None:
        print(f"  AGENT: {text}")
        if self.voice:
            subprocess.run(["say", "-v", self.voice, text], check=False)

    def listen(self, kind: str) -> Optional[str]:
        return input("  YOU (1/2/3, empty = no answer): " if kind == "call" else "  YOU: ").strip() or None
