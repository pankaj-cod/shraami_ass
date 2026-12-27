# Repair visit voice agent

Calls customers about tomorrow's appliance repair visits, collects the details, builds the technician schedule and passes doubtful or urgent cases to a person. Text simulation with mock data only.

- [docs/build_report.pdf](docs/build_report.pdf): every build step with the reasoning
- [docs/integration_design.pdf](docs/integration_design.pdf): one-page integration design
- [results/test_cases.md](results/test_cases.md): the 8 test cases
- [finetune/samples.jsonl](finetune/samples.jsonl): 10 training examples
- LangSmith traces: [successful run](https://aws.smith.langchain.com/public/a50473d5-f644-4480-a1b4-f7b024a59fb4/r/01a2b5f9-64e5-71ef-9fef-e8e492802236?start_time=2026-12-27T05%3A29%3A10.117383Z) (customer 9, Hindi call with an FAQ answer) and [failed run](https://aws.smith.langchain.com/public/128fd74f-2d0e-4222-ba72-23808693c4ac/r/01a2b5fc-7e4f-72f6-a76a-aa36b27465a5?start_time=2026-12-27T05%3A32%3A33.237049Z) (customer 1, model name that does not exist, fallback switched off on purpose)

## Flow

```mermaid
flowchart TD
  S([10 visits for tomorrow]) --> C["<b>1 Calling agent</b><br/>menu: 1 confirm, 2 cancel, 3 reschedule"]
  C -->|"no answer / wrong key<br/>tries left"| C
  C -->|"1 or 3"| D["<b>2 Detail agent</b><br/>problem, landmark, time slot"]
  D -->|"detail missing or unclear"| D
  D -->|"customer asks something"| F["<b>FAQ agent (RAG)</b><br/>answer, or say 'I do not know'"]
  F --> D
  C -->|"2, opt-out, danger,<br/>tries used up"| X
  D -->|"done, danger,<br/>changed mind"| X["<b>3 Decision agent</b><br/>confirm, move, release or hold"]
  F -->|"nothing left to ask"| X
  X -->|"any open issue"| H["<b>Human handoff</b><br/>queue with priority"]
  X -->|"clear"| L["Save call"]
  H --> N{More visits?}
  L --> N
  N -->|yes| C
  N -->|no| W["<b>Fill freed slots</b><br/>from the waiting list"]
  W --> E([Final schedule])
```

**Main idea: the model reads, code decides.** The language model turns Hindi, Hinglish or English into JSON. Plain code checks that JSON and makes every booking, cancellation, safety and do-not-call decision.

## Setup

Needs Docker, [uv](https://docs.astral.sh/uv/) (or Python 3.12) and [Ollama](https://ollama.com).

```bash
ollama pull llama3 && ollama pull nomic-embed-text
uv venv --python 3.12 .venv && source .venv/bin/activate
uv pip install -r requirements.txt
cp .env.example .env
docker compose up -d --wait
```

On a machine with 8 GB of memory, set Docker Desktop's memory limit to 2 GB (Settings, Resources). Otherwise Docker and `llama3` compete for memory and replies become very slow.

## Run

With Docker and Ollama open, one command runs the whole project: setup, databases, tests, all 10 calls and the database queries.

```bash
make
```

`make help` lists the rest, such as `make call N=6` to play a customer and `make stop` to stop the databases. The same steps without `make`, with `.venv` active:

| Command | What it does |
|---|---|
| `python -m voice_agent day` | Resets the mock data, calls all 10 customers, builds the schedule |
| `python -m voice_agent call 5` | You play customer 5 in the terminal (add `--voice` on macOS to hear the agent) |
| `python -m voice_agent show` | Prints the schedule and the human queue |
| `python -m scripts.export_results` | Writes `results/` from the databases (after `day`) |
| `pytest -q` | Tests the logic in separate test databases, with no model needed |
| `python -m scripts.check_rag` | Checks the FAQ agent with the real model |
| `python -m scripts.check_extraction` | Checks Hindi, Hinglish and English extraction with the real model |
| `python -m scripts.langsmith_traces` | Records one successful and one failed trace (needs a LangSmith key in `.env`) |

Database queries for the demo:

```bash
docker compose exec -T postgres psql -U repair < db/queries.sql
docker compose exec -T mongo mongosh --quiet repair < db/mongo_queries.js
```

## Which data goes in which database, and why

**PostgreSQL** holds customers, visits, technicians, waiting list, call responses and the schedule. These are facts that point at each other and must never disagree. Foreign keys stop a schedule row for a visit that does not exist, transactions change a visit and its slot together, and a `UNIQUE` constraint prevents double booking.

**MongoDB** holds call transcripts, extracted JSON and decision logs. Each call has a different shape: some have two turns, some have ten, some have an FAQ lookup. They are written once and read back whole, so one document per call fits better than many joined tables. If the JSON format gains a field, old documents stay valid.

Rule of thumb: if a wrong value sends a technician to the wrong door, it is in PostgreSQL. If it explains why something happened, it is in MongoDB.

## No double booking

`UNIQUE (visit_date, slot_id, technician_id)` on `schedule`. Checking first in Python is not enough, because two calls could both see the slot as free. With the constraint, the database accepts one and rejects the other. `tests/test_flow.py` has 20 threads race for one slot, and exactly one wins.

## What happens in each test case

| # | Customer | System |
|---|---|---|
| 1 | Presses 7 | Saves `wrong_key`, repeats the menu. After 3 wrong keys, a human takes over |
| 2 | Does not answer | Saves both attempts, holds the slot, human follows up |
| 3 | Presses 1, then "I will not be home" | The words overrule the key. Offers another time, and if away all day frees the slot |
| 4 | "Sometime after lunch, maybe" | Asks once for an exact time, then a human. Never guesses |
| 5 | Wants a full slot | Says it is full, offers the open ones, moves the visit |
| 6 | Burning smell | Safety advice at once, stops asking questions, priority 1 to a human |
| 7 | "How much will the repair cost?" | Says it does not know, human calls back. The visit still goes ahead |
| 8 | "Do not call me again" | Stops, sets `do_not_call`, never dialled again, human settles the visit without phoning |

## Code map

| File | Job |
|---|---|
| `voice_agent/graph.py` | LangGraph wiring |
| `voice_agent/calling_agent.py`, `detail_agent.py`, `decision_agent.py` | The three agents |
| `voice_agent/understand.py` | LangChain prompt and structured output |
| `voice_agent/rules.py` | Safety, opt-out, cancel and time rules, and checks on the model |
| `voice_agent/rag.py`, `kb/` | FAQ agent and its knowledge base |
| `voice_agent/postgres.py`, `mongo.py`, `db/` | Databases |
| `voice_agent/channels.py` | Simulated phone line. Replace it for Twilio or Exotel |

## Assumptions and limits

- Any technician can repair any appliance.
- Waiting-list customers have already agreed to take a freed slot, so they are not called again.
- "On hold" means the technician is reserved but must not leave until a person clears the case.
- The keyword rules cover common phrasings, not all of them. Unmatched replies go to the model, and an unclear time goes to a person.
- The human queue is a MongoDB query. There is no screen for staff.
