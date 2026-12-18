from langchain_core.agents import AgentFinish

from ..classes.State import ReactAgent, TripPlan, TripChangeReactAgent
from ..classes.Struct import UseTool, UseChangeTool, Search, AskUser, ChoicePlan
from ...interfaces.NodeABC import IToolNode
from ...log.Log import logger


def conditional_condition(state: ReactAgent) -> str:
    if isinstance(state.plan, list):
        return "tool_node"
    if isinstance(state.plan, AgentFinish):
        state.output = state.plan.log
        print(60 * "-")
        if state.is_log:
            logger.info(state.output)
        state.plan = None
        return "__end__"
    return "__end__"
"""
    创建旅游规划的条件边
"""
def trip_plan_info_conditional_condition(state: TripPlan) -> str:
    if state.qus is None:
        return "__end__"
    else:
        return "user_info_node"

def trip_plan_tool_conditional_condition(state: TripPlan) -> str:
    if isinstance(state.plan, UseTool):
        return "tool"
    else:
        return "__end__"
def trip_plan_change_tool_conditional_condition(state: TripChangeReactAgent) -> str:
    if isinstance(state.plan, UseChangeTool):
        return "tool"
    elif isinstance(state.plan, AskUser):
        return "ask_use"
    elif isinstance(state.plan, ChoicePlan):
        return "choice"
    else:
        return "__end__"