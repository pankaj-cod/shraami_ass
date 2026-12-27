"""Try the real model on replies that appear in neither the prompt nor the training samples.

Problem and landmark are free text, so we check for a key word rather than an exact match.
"""
from voice_agent.understand import understand

CASES = [  # asked, reply, field, word expected in it (None = field must stay empty)
    ("problem", "गीज़र पानी गरम नहीं कर रहा", "appliance_problem", "heat|hot|warm"),
    ("problem", "Machine se bahut awaaz aa rahi hai", "appliance_problem", "nois|sound|loud"),
    ("problem", "The freezer has too much ice", "appliance_problem", "ice"),
    ("landmark", "रेलवे स्टेशन के पीछे", "landmark", "station"),
    ("landmark", "Government school ke paas", "landmark", "school"),
    ("landmark", "How long will it take?", "question", "long|time"),
    ("problem", "hmm I don't know", "appliance_problem", None),
]

if __name__ == "__main__":
    import re
    good = 0
    for asked, text, field, expected in CASES:
        reply, source = understand(text, asked, "09-11")
        got = getattr(reply, field)
        ok = (got is None) if expected is None else bool(got and re.search(expected, got, re.I))
        good += ok
        print(f"{'ok ' if ok else 'BAD'} [{source}] {text}  ->  {field}={got!r}", flush=True)
    print(f"{good}/{len(CASES)} correct")
