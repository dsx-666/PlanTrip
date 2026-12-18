import asyncio
import time
from datetime import datetime
from typing import List, Tuple, Any, Dict, Union
from langchain_core.agents import AgentAction, AgentFinish
from langchain_core.exceptions import OutputParserException
from langchain_core.runnables import Runnable
from langchain_core.tools import BaseTool
from pydantic import BaseModel

from .Wait import wait_change_input
from ..classes.Struct import RouteDecision, Attraction, RouteToolDecision, RouteChangeDecision
from ..function.Wait import wait_input
from .UseFunction import check_steps, check_max_steps, choice_attraction, summary_attraction, summary_trip_attraction
from ..classes.State import ReactAgent, TripLLM, TripPlan, TripChangeReactAgent
from ...llm_use_function.Function import summarize_history
from ...log.Log import logger, show_state_intermediate_steps
from ...interfaces.NodeABC import IToolNode
from ...interfaces.StateABC import IState
from ...classes.ModelClass import Agent
from ...middleware.TripTools import search_attraction,plan_trip
from ...prompt.TripChatPrompt import trip_plan_tack_info_prompt, trip_prompt,trip_change_prompt
from ...sql.UseSQL import get_chat_records_by_id
import time
"""
   这是数据分析的工作流节点
"""
def create_react_agent_node(agent: Agent):
    # 这是一个异步节点
    agent = agent.get_model()
    async def react_agent_node(state: ReactAgent) -> ReactAgent:
        retry_count = 0

        while retry_count < state.max_retries:
            try:
                #调用 agent
                response = await agent.ainvoke({
                    **state.input_config,
                    "intermediate_steps": state.intermediate_steps
                })
                state.plan = response
                return state

            except OutputParserException as e:
                # LLM 格式错误 - 记录步骤，继续循环
                retry_count += 1
                state.intermediate_steps.append((
                    AgentAction(tool="_retry_", tool_input={}, log="格式错误"),
                    f"输出格式错误，第{retry_count}次重试：{str(e)}"
                ))

                await asyncio.sleep(0.5)
                continue

            except (TimeoutError, ConnectionError) as e:
                # 网络错误 - 指数退避
                retry_count += 1
                delay = 2 ** retry_count
                await asyncio.sleep(delay)  # 非阻塞等待
                continue

            except Exception as e:
                # 其他错误 - 直接抛出或返回错误状态
                # 建议：抛出异常让 LangGraph 的全局错误处理器接管
                raise e

        # 超过重试次数
        raise RuntimeError(f"超过最大重试次数 ({state.max_retries})")

    return react_agent_node



def create_tool_node(agent:Agent,tool_use: IToolNode):
    async def tool_node(state: ReactAgent) -> ReactAgent:
        try:
            if state.is_log:
                logger.info(f"执行工具：{state.plan}")
            use_tool = await tool_use(state)
            for action, observation in use_tool:
                # 将观察结果添加到 intermediate_steps
                state.intermediate_steps.append((action, observation))
                # 先进行判断之后再改变状态否则会照成一些影响
                await check_steps(state,agent.get_llm())
                state.step += 1
                if state.is_log:
                    logger.info(f"工具 {action.tool} 执行完成,{observation}")
            show_state_intermediate_steps(state)
        except Exception as e:
            raise

        # 清空 plan，让 Agent 重新规划下一步
        state.plan = None
        # 检查步骤数
        check_max_steps(state)
        return state
    return tool_node

def creat_flf():

    async def flf(state: ReactAgent):
        from ...model.LLM import llm
        from ...middleware.Tools import use_rag
        from ...prompt.AnalyzePrompt import few_shot, choice_prompt, prompt_data, str_choice
        from ...chain.ChainFunction import  get_user_datasource_file

        rag = use_rag.run({"query": state.input_config["input"], "user_id": state.input_config["userid"]})
        # if rag == None:
        rag = ""

        important = get_user_datasource_file(state.input_config["userid"], state.input_config["chatid"])
        # 中间链
        chain = few_shot | llm
        res = await chain.ainvoke(
            {
                "choice": str_choice,
                "input": state.input_config["input"],
                "prompt": choice_prompt
            }
        )
        state.input_config = {**state.input_config, "prompt": prompt_data[res.content], "rag_context": [rag], "important": important}

        return state
    return flf


"""
    这是Trip的工作流的节点
"""
def create_trip_history_node(agent:Agent):
    async def load_history_node(state: TripLLM) -> TripLLM:
        # messages = get_chat_records_by_id(state.userid, state.chatid)
        # state.input_config['summary'] = await summarize_history(agent.get_llm(),messages[:2*state.max_history])
        # state.input_config['history'] = messages[state.max_history*2:-1]
        # state.input_config['input'] = messages[-1]
        return state
    return load_history_node

def create_trip_rag_node(agent:Agent):
    async def load_rag_node(state: TripLLM) -> TripLLM:
        # pass
        return  state
    return load_rag_node
def create_trip_user_node(agent:Agent):
    async def load_user_node(state: TripLLM) -> TripLLM:
        # pass
        return  state
    return load_user_node


def create_ask_node(agent:Agent):
    async def ask_node(state: TripLLM) -> TripLLM:
        chain = trip_prompt|agent.get_llm()
        state.output = await chain.ainvoke(state.input_config)
        if state.is_log:
            logger.info(state.output)
        return  state
    return ask_node

"""
    这是旅游规划的工作流节点
"""

def create_trip_plan_rag_node(agent:Agent):
    async def load_rag_node(state: TripPlan) -> TripPlan:
        # pass

        return  state
    return load_rag_node

def create_trip_plan_user_node(agent:Agent):
    async def load_user_node(state: TripPlan) -> TripPlan:
        # pass

        return  state
    return load_user_node

def create_user_info_node(agent:Agent):
    async def user_info_node(state: TripPlan) -> TripPlan:
        """询问用户信息节点"""
        print("user_info_node")
        # 这里可以调用LLM来询问用户更多信息
        structured_llm = agent.get_llm().with_structured_output(RouteDecision)
        temp_llm = state.info_prompt | structured_llm
        next_ = await temp_llm.ainvoke({"info":state.user_info,**state.input_config})
        next_ = next_.root
        if next_.status == "finished":
            state.summary = next_.summary
            state.info_summary = next_.summary
            if state.ws_client:
                await state.ws_client.send_message({
                    "type": "chat",
                    "content": state.summary
                })
            print(next_.summary)
            if state.is_log:
                logger.info(f"{next_.summary}")
            state.qus = None
        else:
            if state.is_log:
                logger.info(next_.qus)
            state.qus = next_.qus
            user = await wait_input(state)

            state.user_info.append({"qus":next_.qus, "ans":user})
        # 暂时直接返回状态

        return state
    return user_info_node

def create_use_tool_node(agent:Agent, tool_use:IToolNode):
    async def use_tool_node(state: TripPlan) -> TripPlan:
        """工具节点"""
        try:
            if state.plan.fun_name == "get_view":
                state.attractions = await tool_use(state.plan.fun_name, state.plan.params)
            state.tool_info.append({"函数名称":state.plan.fun_name,"参数":state.plan.params,"结果":state.attractions})
            print(state.tool_info)
            return state
        except Exception as e:
            if state.is_log:
                logger.error(f"工具执行失败: {e}")
            state.tool_info.append(f"工具执行失败: {e}")
            return state
    return use_tool_node



def create_attraction_query_node(agent:Agent, tool_use:IToolNode):

    async def attraction_query_node(state: TripPlan) -> TripPlan:
        """ 景点查询节点 """
        print("attraction_query_node")
        try:
            if state.is_log:
                logger.info("景点查询节点")
            tools = tool_use.get_tool()
            temp_llm = state.tool_prompt | agent.get_llm().bind_tools(tool_use.get_tool()).with_structured_output(RouteToolDecision)
            response = await temp_llm.ainvoke({"info":state.user_info,"attraction":state.attractions,"sum_info":state.info_summary,"tool_info":state.tool_info,**state.input_config})
            state.plan = response.root
            return state
        except Exception as e:
            if state.is_log:
                logger.error(f"景点查询失败: {e}")
            raise e

    return attraction_query_node

def create_attraction_filter_node(agent:Agent):
    async def attraction_filter_node(state: TripPlan) -> TripPlan:
        """景点筛选节点 - 基于用户信息筛选景点"""
        print("attraction_filter_node")

        try:
            if state.is_log:
                logger.info("景点筛选节点")
            temp: Attraction =  await choice_attraction(state,agent.get_llm())
            add = temp.add
            choice = temp.choice
            state.city = temp.city
            state.day = temp.day
            state.date = temp.date
            print(add)
            print(choice)
            print(temp.date)
            state.filtered_attractions = search_attraction(state.city,add+choice)

            return state
        except Exception as e:
            if state.is_log:
                logger.error(f"景点筛选失败: {e}")
            raise e

        # return state
    return attraction_filter_node

def create_clustering_plan_node():
    async def clustering_plan_node(state: TripPlan) -> TripPlan:
        """聚类规划节点 - 按天规划景点"""
        print("clustering_plan_node")
        try:
            if state.is_log:
                logger.info("聚类规划节点")
            plan_trip(state.filtered_attractions,state.day)
            # 改变filtered_attractions数据
            print(state.filtered_attractions)
        except Exception as e:
            if state.is_log:
                logger.error(f"聚类规划失败: {e}")
            raise e
        return state
    return clustering_plan_node

def create_daily_summary_node(agent:Agent):
    async def daily_summary_node(state: TripPlan) -> TripPlan:
        """每日总结节点"""
        print("daily_summary_node")
        try:
            if state.is_log:
                logger.info("每日总结节点")
            await summary_attraction(state,agent.get_llm())
            print(state.filtered_attractions)
            # 生成一次景点的总结
        except Exception as e:
            if state.is_log:
                logger.error(f"每日总结失败: {e}")
            raise e
        return state
    return daily_summary_node

def create_overall_summary_node(agent:Agent):
    async def overall_summary_node(state: TripPlan) -> TripPlan:
        """总体总结节点"""
        print("overall_summary_node")
        try:
            if state.is_log:
                logger.info("总体总结节点")

            # 生成总体总结
            await summary_trip_attraction(state,agent.get_llm())

        except Exception as e:
            if state.is_log:
                logger.error(f"总体总结失败: {e}")
            raise e
        # await state.ws_client.close()
        return state


    return overall_summary_node

"""
    这是旅游规划动态调整的工作流节点
"""
def create_use_llm_node(agent:Agent, tool_use:IToolNode):
    async def use_llm_node(state: TripChangeReactAgent) -> TripChangeReactAgent:
        """工具节点"""
        try:
            if state.step > state.max_step:
                raise Exception("超过最大步骤")
            temp_llm = trip_change_prompt | agent.get_llm().bind_tools(tool_use.get_tool()).with_structured_output(RouteChangeDecision)
            state.plan = await temp_llm.ainvoke({"attraction":state.attractions,"time":datetime.now().strftime("%Y-%m-%d %H:%M:%S"),"tool_info":state.intermediate_steps,"history":state.history,"user_info":state.user_info,**state.input_config})
            state.plan = state.plan.root
            print(state.plan)
            state.step += 1
            return state
        except Exception as e:
            if state.is_log:
                logger.error(f"工具执行失败: {e}")
            raise e
    return use_llm_node

def create_plan_change_tool_node(agent:Agent, tool_use:IToolNode):
    async def plan_change_tool_node(state: TripChangeReactAgent) -> TripChangeReactAgent:
        """工具节点"""
        try:
            temp = dict()
            # temp[f"第{state.step}步，工具调用的原因"] = state.plan.obs
            temp[f"第{state.step}步，工具调用的信息"] = f"函数名称：{state.plan.fun_name}，函数参数：{state.plan.params}"
            temp[f"第{state.step}步，工具调用的结果"] = await tool_use(state.plan.fun_name, state.plan.params)
            state.intermediate_steps.append(temp)
            # print(temp)
            return state
        except Exception as e:
            if state.is_log:
                logger.error(f"工具执行失败: {e}")
            print(e)
            temp = dict()
            temp[f"第{state.step}步，工具调用的原因"] = state.plan.obs
            temp[f"第{state.step}步，工具调用的结果"] = "工具执行失败"
            state.intermediate_steps.append(temp)
            return state
    return plan_change_tool_node

def create_change_choice_node(agent:Agent):
    async def change_choice_node(state: TripChangeReactAgent) -> TripChangeReactAgent:
        """工具节点"""
        try:
            temp = dict()
            # temp[f"第{state.step}步，工具调用的原因"] = state.plan.obs
            temp[f"第{state.step}步得到choice景点"] = f"景点名称：{state.plan.name}"
            state.intermediate_steps.append(temp)
            state.attractions.append({
                "day":state.plan.day,
                "date":state.plan.date,
                "name": state.plan.name,
                "location": state.plan.location,
                "suggestion": state.plan.suggestion})

            return state
        except Exception as e:
            if state.is_log:
                logger.error(f"工具执行失败: {e}")

            return state
    return change_choice_node
# 动态调整的节点
def create_ask_user_node():
    async def ask_user_node(state: TripChangeReactAgent) -> TripChangeReactAgent:
        """工具节点"""
        try:
            state.user_info.append({f"第{state.step}步，向用户询问问题":state.plan.qus,
                                    f"第{state.step}步，向用户询问的回答":await wait_change_input(state)})
            return state
        except Exception as e:
            if state.is_log:
                logger.error(f"工具执行失败: {e}")
            return state
    return ask_user_node

def create_summary_node():
    async def summary_node(state: TripChangeReactAgent) -> TripChangeReactAgent:
        """工具节点"""
        try:
            state.output = state.plan.summary
            # state.ws_client.sent_message({
            #     "type":"adjust_update",
            #     "context":
            # })
            data = state.attractions
            print(state.output)
            print({"type": "adjust_update", "context": data, "summary": state.output})
            await state.ws_client.send_message({"type":"adjust_update","itemIds":state.itemIds,"context": data,"summary":state.output})
            return state
        except Exception as e:
            if state.is_log:
                logger.error(f"工具执行失败: {e}")
            return state

    return summary_node
