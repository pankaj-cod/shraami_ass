"""Ask the FAQ agent questions it should and should not be able to answer."""
from voice_agent import rag

CASES = [("How much will the repair cost?", None), ("What will it cost to fix my fridge compressor?", None),
         ("Do you sell new washing machines?", None), ("Is there a warranty on the repair?", "warranty-on-repair"),
         ("How much is the inspection visit?", "price-inspection-visit"), ("Can I pay by UPI?", "payment-methods"),
         ("What does a purifier filter change cost?", "price-water-purifier-filter")]

if __name__ == "__main__":
    good = 0
    for question, expected in CASES:
        reply, evidence = rag.answer(question, "en")
        got = evidence["chosen"] if reply else None
        good += got == expected
        print(f"{'ok ' if got == expected else 'BAD'} {question:48} -> {got or 'do not know, send to human'}   retrieved={evidence['retrieved']}", flush=True)
    print(f"{good}/{len(CASES)} correct")
