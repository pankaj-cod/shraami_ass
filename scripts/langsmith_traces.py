"""Record the two LangSmith traces the assignment asks for: one successful run and one failed run.

Needs LANGSMITH_API_KEY in .env. Resets the demo databases.
  success: customer 9 (Hindi details plus a question the FAQ can answer)
  failure: customer 1 with a model name that does not exist. STRICT_LLM=1 switches off the
           fallback, so the error reaches the top of the trace instead of being handled.
Open both runs in LangSmith and use Share to get the public links.
"""
import json
import os
import sys

from langchain_core.tracers.langchain import wait_for_all_tracers

from voice_agent import config, mongo, postgres
from voice_agent.channels import ScriptedCustomer
from voice_agent.graph import call_customer


def main() -> None:
    if not os.getenv("LANGSMITH_API_KEY"):
        sys.exit("Set LANGSMITH_API_KEY in .env first (https://smith.langchain.com, Settings, API Keys).")
    os.environ["LANGSMITH_TRACING"] = "true"
    postgres.reset()
    mongo.reset()
    scenarios = json.loads((config.ROOT / "data" / "scenarios.json").read_text(encoding="utf-8"))
    visits = {v["id"]: v for v in postgres.tomorrows_visits()}

    def call(visit_id: int) -> dict:
        s = scenarios[str(visit_id)]
        return call_customer(visits[visit_id], ScriptedCustomer(s["calls"], s["replies"]), postgres.slot_labels())

    print("Successful run:", call(9)["action"])
    os.environ["STRICT_LLM"] = "1"
    config.LLM_MODEL = "model-that-does-not-exist"
    try:
        call(1)
        sys.exit("The second run was meant to fail but did not.")
    except Exception as error:
        print("Failed run, as intended:", type(error).__name__, str(error)[:100])
    wait_for_all_tracers()
    print(f"Open project '{os.getenv('LANGSMITH_PROJECT', 'default')}': runs call_visit_9 (green) and call_visit_1 (red).")


if __name__ == "__main__":
    main()
