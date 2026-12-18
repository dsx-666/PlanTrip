import jwt
from fastapi import HTTPException

from ..model.Agent import agent_class

from ..graph.function.CreateWorkFlow import TripPlanWorkFlow, TripChangePlanWorkFlow
from ..graph.classes.WorkFlow import AgentWorkFlowBuild
from ..prompt.TripChatPrompt import trip_plan_tack_info_prompt, trip_plan_tool_prompt
from ..middleware.TripTools import tools, change_tools
from ..graph.classes.ToolNode import PlanToolUse
from ..graph.classes.State import CreateState, TripPlan, TripChangeReactAgent




async def use_agent(res,ws):
    if res['type'] == "init_userMsg":
        ws.state = CreateState()
        personality = res["personality"]
        if not personality:
            personality = "无"

        state = ws.state
        tool_use = PlanToolUse(tools)
        input_config = {
            "input": f"{res['context']}",
            "rag_context": "无",
            "user": f"{personality}"
        }
        state.create_state(TripPlan,
                           input_config=input_config,
                           is_log=False,
                           info_prompt=trip_plan_tack_info_prompt,
                           tool_prompt=trip_plan_tool_prompt,
                           ws_client=ws
                           )
        work = AgentWorkFlowBuild()
        work.create_graph(TripPlan, TripPlanWorkFlow, agent=agent_class, tool_use=tool_use)
        await work(state())
    elif res['type'] == "adjust_request":
        ws.state = CreateState()
        personality = res["personality"]
        if not personality:
            personality = "无"

        state = ws.state
        tool_use = PlanToolUse(change_tools)
        input_config = {
            "reason": f"{res['reason']}",
            "rag_context": "无",
            "user": f"{personality}",
            "history": [] if res['history'] is None else res['history'],
            "location":res['position'],
            "all_attraction": res['allPlan'],
            "change_attraction":res["adjust"],
            "preferences":res['newPreferences']
        }
        state.create_state(TripChangeReactAgent,
                           input_config=input_config,
                           is_log=False,
                           ws_client=ws,
                           itemIds = res['itemIds']
                           )
        work = AgentWorkFlowBuild()
        work.create_graph(TripChangeReactAgent, TripChangePlanWorkFlow, agent=agent_class, tool_use=tool_use)

        await work(state())