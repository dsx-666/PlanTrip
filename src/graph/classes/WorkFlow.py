import time
from typing import Any, Union, Type

from langchain_core.agents import AgentAction, AgentFinish
from langchain_core.exceptions import OutputParserException
from langchain_core.runnables import Runnable
from langgraph.constants import END, START
from langgraph.graph import StateGraph
from langgraph.graph.state import CompiledStateGraph

from ..function.CreateNode import create_react_agent_node,create_tool_node,creat_flf
from ...llm_use_function.Function import summarize_all
from ...interfaces.NodeABC import IToolNode
from ...interfaces.StateABC import IState
from ...interfaces.WorkFlowABC import IWorkFlow, CWorkFlow
from ...log.Log import logger, show_state_intermediate_steps
from typing import TypeVar,Generic
from ...graph.classes.State import ReactAgent
from ...model.LLM import llm
from ..function.UseFunction import *
from ..function.CreateConditionEdge import *
from ...classes.ModelClass import Agent
class AgentWorkFlowBuild(IWorkFlow):
    """ react agent 的工作流 """
    def __init__(self):
        self.graph:Union[StateGraph,CompiledStateGraph,None] = None


    def create_graph(self,class_state:Type[IState],class_workflow:Type[CWorkFlow],**kwargs) -> None:
        """
        用于创建graph
        :param class_state:状态类
        :param class_workflow:状态工作流
        :param kwargs:需要的其他的参数
        """
        self.graph = StateGraph(class_state)
        class_workflow.create_workflow(**kwargs,graph=self.graph)
        # 编译 graph 使其可执行
        self.graph = self.graph.compile()

    async def run(self, inputs:IState)->Any:
        return await self.graph.ainvoke(inputs)

    async def __call__(self, inputs: IState) -> Any:
        return await self.graph.ainvoke(inputs)









