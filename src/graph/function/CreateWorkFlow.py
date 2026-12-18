from langchain_core.runnables import Runnable
from langgraph.constants import END, START
from langgraph.graph import StateGraph
from typing_extensions import override
from ...classes.ModelClass import Agent
from .CreateConditionEdge import conditional_condition, trip_plan_info_conditional_condition, \
    trip_plan_tool_conditional_condition, trip_plan_change_tool_conditional_condition
from .CreateNode import *
from ...interfaces.NodeABC import IToolNode
from ...interfaces.WorkFlowABC import CWorkFlow

"""
    创建数据分析的工作流
"""

class ReactAgentWorkFlow(CWorkFlow):
    @staticmethod
    def create_workflow(**kwargs)->None:
        """
        里面有
        graph
        tool_use
        agent
        """
        try:
            graph: StateGraph = kwargs.get("graph")
            tool_use: IToolNode = kwargs.get("tool_use")
            agent: Agent = kwargs.get("agent")
            graph.add_node("flf_node", creat_flf())
            graph.add_node("react_agent_node", create_react_agent_node(agent))
            graph.add_node("tool_node", create_tool_node(agent,tool_use))
            graph.add_edge("tool_node", "react_agent_node")
            graph.add_conditional_edges("react_agent_node",
                                        conditional_condition,
                                        {
                                            "__end__": END,
                                            "tool_node": "tool_node",
                                        }
                                        )
            graph.add_edge(START, "flf_node")
            graph.add_edge("flf_node", "react_agent_node")

        except Exception as e:
            raise e
"""
    创建旅游对话的工作流
"""
class TripWorkFlow(CWorkFlow):
    @staticmethod
    def create_workflow(**kwargs)->None:
        """
        里面有
        graph
        llm
        """
        try:
            graph: StateGraph = kwargs.get("graph")
            agent:Agent = kwargs.get("llm")
            graph.add_node("history_node", create_trip_history_node(agent))
            graph.add_node("rag_node", create_trip_rag_node(agent))
            graph.add_node("user_node", create_trip_user_node(agent))
            graph.add_node("ask_node", create_ask_node(agent))
            graph.add_edge("user_node", "history_node")
            graph.add_edge("history_node", "rag_node")
            graph.add_edge(START, "user_node")
            graph.add_edge("rag_node", "ask_node")
            graph.add_edge("ask_node", END)
        except Exception as e:
            raise e

"""
    创建旅游规划的工作流(LLM)
"""
class TripPlanWorkFlow(CWorkFlow):
    @staticmethod
    def create_workflow(**kwargs)->None:
        """
        里面有
        graph
        agent
        tool_use
        """
        try:
            graph: StateGraph = kwargs.get("graph")
            agent:Agent = kwargs.get("agent")
            tool_use: IToolNode = kwargs.get("tool_use")

            # 添加节点
            graph.add_node("clustering_plan_node", create_clustering_plan_node())
            graph.add_node("daily_summary_node",create_daily_summary_node(agent))
            graph.add_node("overall_summary_node", create_overall_summary_node(agent))

            graph.add_node("user_info_node", create_user_info_node(agent))
            graph.add_node("query_attraction_node", create_attraction_query_node(agent, tool_use))
            graph.add_node("tool_node",create_use_tool_node(agent, tool_use))
            graph.add_node("attraction_filter_node",create_attraction_filter_node(agent))

            # 添加边

            graph.add_edge(START,"user_info_node")

            graph.add_edge("attraction_filter_node", "clustering_plan_node")
            graph.add_edge("clustering_plan_node","daily_summary_node")
            graph.add_edge("daily_summary_node", "overall_summary_node")

            graph.add_edge("tool_node", "query_attraction_node")
            graph.add_edge("overall_summary_node", END)
            # 条件边
            graph.add_conditional_edges("query_attraction_node",
                                        trip_plan_tool_conditional_condition,
                                        {
                                            "__end__": "attraction_filter_node",
                                            "tool": "tool_node"
                                        }
                                        )
            graph.add_conditional_edges("user_info_node",
                                        trip_plan_info_conditional_condition,
                                        {
                                            "__end__": "query_attraction_node",
                                            "user_info_node": "user_info_node",
                                        }
                                        )


        except Exception as e:
            raise e
"""
    创建旅游时动态调整规划的agent

"""
class TripChangePlanWorkFlow(CWorkFlow):
    @staticmethod
    def create_workflow(**kwargs)->None:
        """
        里面有
        graph
        agent
        tool_use
        """
        try:
            graph: StateGraph = kwargs.get("graph")
            agent:Agent = kwargs.get("agent")
            tool_use: IToolNode = kwargs.get("tool_use")

            # 添加节点
            graph.add_node("ask_user_node",create_ask_user_node())
            graph.add_node("use_llm_node", create_use_llm_node(agent, tool_use))
            graph.add_node("plan_change_tool_node",create_plan_change_tool_node(agent, tool_use))
            graph.add_node("change_choice_node", create_change_choice_node(agent))
            graph.add_node("summary_node",create_summary_node())

            # 添加边
            graph.add_edge(START,"use_llm_node")
            graph.add_edge("plan_change_tool_node", "use_llm_node")
            graph.add_edge("ask_user_node", "use_llm_node")
            graph.add_edge("change_choice_node", "use_llm_node")
            graph.add_edge("summary_node",END)
            graph.add_conditional_edges("use_llm_node",
                                        trip_plan_change_tool_conditional_condition,
                                        {
                                            "choice":"change_choice_node",
                                            "tool": "plan_change_tool_node",
                                            "ask_use": "ask_user_node",
                                            "__end__": "summary_node"
                                        }
                                        )


        except Exception as e:
            raise e