"""Wires the agents together with LangGraph.

call graph (one customer):  calling_agent -> detail_agent <-> faq_agent -> decision_agent -> human_handoff | save_call
day graph (all customers):  call_next (loop) -> build_schedule
"""
import operator
from typing import Annotated, Callable, TypedDict

from langgraph.graph import END, START, StateGraph

from . import postgres
from .calling_agent import after_call, calling_agent
from .channels import Channel
from .decision_agent import after_decision, decision_agent, fill_from_waiting_list, hold_after_crash, human_handoff, save_call
from .detail_agent import after_detail, detail_agent, faq_agent
from .state import CallContext, CallState


def build_call_graph():
    g = StateGraph(CallState, context_schema=CallContext)
    for node in (calling_agent, detail_agent, faq_agent, decision_agent, human_handoff, save_call):
        g.add_node(node.__name__, node)
    g.add_edge(START, "calling_agent")
    g.add_conditional_edges("calling_agent", after_call, ["calling_agent", "detail_agent", "decision_agent"])
    g.add_conditional_edges("detail_agent", after_detail, ["detail_agent", "faq_agent", "decision_agent"])
    g.add_conditional_edges("faq_agent", after_detail, ["detail_agent", "decision_agent"])
    g.add_conditional_edges("decision_agent", after_decision, ["human_handoff", "save_call"])
    g.add_edge("human_handoff", END)
    g.add_edge("save_call", END)
    return g.compile(name="repair_call")


CALL_GRAPH = build_call_graph()


def call_customer(visit: dict, channel: Channel, slots: dict[str, str]) -> dict:
    return CALL_GRAPH.invoke({"visit": visit}, context=CallContext(channel=channel, slots=slots),
                             config={"run_name": f"call_visit_{visit['id']}", "tags": ["repair-call"], "recursion_limit": 40})


class DayState(TypedDict, total=False):
    to_call: list[dict]
    results: Annotated[list[dict], operator.add]
    waiting_list: list[dict]


def build_day_graph(channel_for: Callable[[dict], Channel], on_result: Callable[[dict], None] = lambda r: None):
    slots = postgres.slot_labels()

    def call_next(state: DayState) -> dict:
        visit, *rest = state["to_call"]
        try:
            result = call_customer(visit, channel_for(visit), slots)
        except Exception as error:  # one broken call must not stop the other nine
            result = hold_after_crash(visit, error)
        on_result(result)
        return {"to_call": rest, "results": [result]}

    def build_schedule(state: DayState) -> dict:
        # Runs after every call, so booked customers get first choice of freed slots.
        return {"waiting_list": fill_from_waiting_list(slots)}

    def more_calls(state: DayState) -> str:
        return "call_next" if state["to_call"] else "build_schedule"

    g = StateGraph(DayState)
    g.add_node("call_next", call_next)
    g.add_node("build_schedule", build_schedule)
    g.add_conditional_edges(START, more_calls, ["call_next", "build_schedule"])
    g.add_conditional_edges("call_next", more_calls, ["call_next", "build_schedule"])
    g.add_edge("build_schedule", END)
    return g.compile(name="repair_day")
