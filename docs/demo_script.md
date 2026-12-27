# 3 minute demo video: what to show

Before recording: close other apps, run `docker compose up -d --wait`, then run `python -m voice_agent day` once so the model is loaded and the results are ready.

| Time | Show | Say |
|---|---|---|
| 0:00 | Flow diagram in the README | "The model reads what the customer says. Code makes the decisions." |
| 0:25 | `python -m voice_agent call 6`, press 1, type "There is a burning smell" | Safety advice at once, no more questions, priority 1 to a person |
| 0:55 | `results/test_cases.md`, cases 3, 4 and 7 | Words overrule the key. No guessing. "I do not know" and the visit still goes ahead |
| 1:35 | `python -m voice_agent day` output, end of the file `results/day_run.txt` | Freed slots filled from the waiting list, one reason per row |
| 1:55 | `docker compose exec -T postgres psql -U repair < db/queries.sql` and the `UNIQUE` line in `db/schema.sql` | Why a slot cannot be booked twice |
| 2:20 | `docker compose exec -T mongo mongosh --quiet repair < db/mongo_queries.js` | Cases sent to a human, most urgent first |
| 2:40 | The two LangSmith traces | One success, one failure |

`call` resets the databases. Record that part first, then run `day` again before showing the database queries.
