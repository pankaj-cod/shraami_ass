"""Write finetune/samples.jsonl: 10 chat-format examples that turn a reply into CustomerReply JSON.

Each target is validated against the same schema the live system uses, so the two cannot drift apart.
"""
import json

from voice_agent import config
from voice_agent.schemas import CustomerReply
from voice_agent.understand import SYSTEM

# (question asked, reply, fields that differ from the defaults)
EXAMPLES = [
    ("problem", "वॉशिंग मशीन से पानी लीक हो रहा है", dict(language="hi", intent="give_details", appliance_problem="Washing machine is leaking water")),
    ("problem", "Fridge bilkul thanda nahi kar raha", dict(language="hinglish", intent="give_details", appliance_problem="Fridge is not cooling at all")),
    ("problem", "The microwave turns on but does not heat food", dict(language="en", intent="give_details", appliance_problem="Microwave turns on but does not heat")),
    ("problem", "मशीन से जलने की बदबू आ रही है", dict(language="hi", intent="give_details", appliance_problem="Burning smell from the machine", urgent=True)),
    ("landmark", "हनुमान मंदिर के सामने, दूसरी गली", dict(language="hi", intent="give_details", landmark="Opposite Hanuman Mandir, second lane")),
    ("landmark", "SBI bank ke bagal mein", dict(language="hinglish", intent="give_details", landmark="Next to SBI Bank")),
    ("slot", "शाम को 4 बजे के बाद आइए", dict(language="hi", intent="give_details", preferred_slot="16-18", slot_certainty="exact")),
    ("slot", "Come sometime after lunch, maybe", dict(language="en", intent="unclear", slot_certainty="vague")),
    ("slot", "Kal main ghar par nahi hoon", dict(language="hinglish", intent="not_home")),
    ("landmark", "Kya aap card lete hain?", dict(language="hinglish", intent="question", question="Do you take cards?")),
]


def main() -> None:
    path = config.ROOT / "finetune" / "samples.jsonl"
    with path.open("w", encoding="utf-8") as f:
        for asked, text, fields in EXAMPLES:
            target = CustomerReply(**fields).model_dump()
            f.write(json.dumps({"messages": [
                {"role": "system", "content": SYSTEM},
                {"role": "user", "content": f"We asked about: {asked}\nReply: {text}"},
                {"role": "assistant", "content": json.dumps(target, ensure_ascii=False)},
            ]}, ensure_ascii=False) + "\n")
    print(f"Wrote {len(EXAMPLES)} examples to {path.relative_to(config.ROOT)}")


if __name__ == "__main__":
    main()
