# 3 minute demo video: what to show

Before recording: run `make` once, so the results are ready. It can take over 15 minutes on a small laptop, so do not run it on camera.

| Time | Show | Say |
|---|---|---|
| 0:00 | Flow diagram in the README | "The model reads what the customer says. Code makes the decisions." |
| 0:30 | `results/test_cases.md`, cases 3, 4 and 7 | Words overrule the key. No guessing. "I do not know" and the visit still goes ahead |
| 1:10 | `make show` | One reason per row, freed slots filled from the waiting list, most urgent human case first |
| 1:35 | `make queries` and the `UNIQUE` line in `db/schema.sql` | Why there are two databases, and why a slot cannot be booked twice |
| 2:00 | The two LangSmith traces (links in the README) | One success, one deliberate failure |
| 2:25 | `make call N=6`, press 1, type "There is a burning smell" | Safety advice at once, no more questions, priority 1 to a person |

`make call` resets the databases, so keep it last. `make day` brings the full results back.
