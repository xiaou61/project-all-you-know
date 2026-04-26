from langgraph.graph import END, StateGraph

from app.analysis.state import AnalysisState
from app.analysis.workflow import get_workflow_steps


def build_analysis_graph():
    graph = StateGraph(AnalysisState)
    steps = get_workflow_steps()
    for step in steps:
        graph.add_node(step.name, step.handler)

    graph.set_entry_point(steps[0].name)
    for previous, current in zip(steps, steps[1:]):
        graph.add_edge(previous.name, current.name)
    graph.add_edge(steps[-1].name, END)
    return graph.compile()
