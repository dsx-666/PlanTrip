import asyncio
from datetime import datetime
import time
from ..classes.State import ReactAgent,TripPlan
from ...llm_use_function.Function import summarize_all,summarize_rag,is_important
from ..classes.Struct import Attraction, AttractionInfo
from ...prompt.TripChatPrompt import trip_choice_prompt, trip_summary_attraction_prompt, trip_summary_prompt


def check_max_steps(state: ReactAgent):
    if state.step > state.max_step:
        raise RuntimeError(f"超过最大步骤数 ({state.max_step})")




async def check_steps(state: ReactAgent,llm):
    if state.step > state.max_index + 1:
        # 截取超过部分
        removed = state.intermediate_steps.pop(1)
        _, now = removed
        # 处理intermediate_steps
        action, history = state.intermediate_steps[0]
        history = await summarize_all(llm, history, now, state.step - state.max_index - 1)
        state.intermediate_steps[0] = (action, history)
        # 处理RAG
    action, obs = state.intermediate_steps[-1]
    print(60*"-")
    print(state.input_config["rag_context"],type(state.input_config["rag_context"]))
    if action.tool == "use_rag":
        state.input_config["rag_context"].append(obs)
        if len(state.input_config["rag_context"]) > state.max_rag_index + 1:
            e = state.input_config["rag_context"].pop(1)
            state.input_config["rag_context"][0] = await summarize_rag(llm, state.input_config["rag_context"][0], e)
    # 动态添加RAG
    # if is_important(obs, llm):
    #     add_rag(obs)

async def choice_attraction(state: TripPlan,llm):
    temp_llm = trip_choice_prompt | llm.with_structured_output(Attraction)
    ans = await temp_llm.ainvoke({"time":datetime.now().strftime("%Y-%m-%d %H:%M:%S"),"info":state.user_info,"sum_info":state.info_summary,"tool_info":state.tool_info,"attraction":state.attractions,**state.input_config})
    return ans


async def summary_attraction(state: TripPlan,llm):

    temp_llm = trip_summary_attraction_prompt | llm.with_structured_output(AttractionInfo)
    temp_llm = temp_llm
    ans:AttractionInfo = await temp_llm.ainvoke({"info":state.user_info,"tool_info":state.tool_info,"sum_info":state.info_summary,"attraction":state.filtered_attractions,"rag_context":state.input_config["rag_context"],"user":state.input_config["user"]})
    for i in range(len(state.filtered_attractions)):
        state.filtered_attractions[i]["suggestion"] = ans.info[i]

async def summary_trip_attraction(state: TripPlan,llm):
    temp_llm = trip_summary_prompt | llm
    ans = await temp_llm.ainvoke({"info":state.user_info,"tool_info":state.tool_info,"sum_info":state.info_summary,"attraction":state.filtered_attractions,"rag_context":state.input_config["rag_context"],"user":state.input_config["user"]})
    state.overall_summary = ans.content
    temp = dict()
    context = list()
    for data in state.filtered_attractions:
        lon, lat = map(float, data["location"].split(','))
        if data["day"] in temp:
            temp[data["day"]]["name"].append(data["name"])
            temp[data["day"]]["location"].append([lat, lon])
            temp[data["day"]]["suggestion"].append(data["suggestion"])
        else:
            temp[data["day"]] = dict()
            temp[data["day"]]["name"] = [data["name"]]
            temp[data["day"]]["location"] = [[lat, lon]]
            temp[data["day"]]["suggestion"] = [data["suggestion"]]
    for day, info in temp.items():

        combined = list(zip(info["name"], info["location"], info["suggestion"]))
        combined.sort(key=lambda x: x[1][1])
        # 解包回原字典
        temp[day]["name"] = [x[0] for x in combined]
        temp[day]["location"] = [x[1] for x in combined]
        temp[day]["suggestion"] = [x[2] for x in combined]

    for i in range(state.day):
        context.append({
            "day":i+1,
            "date":state.date,
            "name":temp[i]["name"],
            "location":temp[i]["location"],
            "suggestion":temp[i]["suggestion"]
        })
    print({
        "type": "complete",
        "context": context,
        "summary": state.overall_summary
    })
    await state.ws_client.send_message({
        "type": "complete",
        "context": context,
        "summary": state.overall_summary
    })



