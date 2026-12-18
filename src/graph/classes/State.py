from langchain_core.runnables import Runnable
from .Struct import *
from ...interfaces.StateABC import IStateMachine
from typing import TypedDict, List, Tuple, Optional, Union, Type, Any
from pydantic import BaseModel
from langchain_core.agents import AgentAction, AgentStep, AgentFinish
from ...interfaces.WorkFlowABC import IWorkFlow
from ...interfaces.StateABC import IState
# from ...server.Websocket import *

class CreateState(IStateMachine):
    """ 用于创建一个状态 """

    def __init__(self):
        self.state: Optional[IState] = None

    def create_state(self, state_class:Type[IState], **kwargs):
        """
        state_class: 传入的类（比如 ReactAgent 或 PlanState）
        **kwargs: 初始化这个类需要的参数（比如 step=1, max_step=10...）
        """
        # 直接用 类名(**参数) 来实例化
        self.state = state_class(**kwargs)

    def __call__(self) -> IState:
        """
        工作流运行
        """
        return self.state


"""
    这个是数据分析的状态（是React模式下的状态）
"""
class ReactAgent(IState):
    # 输入的配置
    input_config:dict
    # 多轮调用的临时上下文
    intermediate_steps: List[Tuple[AgentAction, str]] = []
    # 计划下一步的执行
    plan: Optional[Union[AgentFinish,List[AgentAction]]] = None
    # 运行步骤
    step: int = 1
    # 运行的最大步骤
    max_step: int
    # 输出
    output: Optional[str] = None
    # 是否进行调试
    is_log:bool
    # RAG数量的最大值
    max_rag_index:int
    # 控制工具调用数量的最大值
    max_index: int
    # 重试的最大次数
    max_retries:int





"""
    这个是Trip普通对话的状态(是用llm)
"""
class TripLLM(IState):
    # 输入配置
    input_config:dict
    # 用户id
    userid: str
    # 对话id
    chatid: str
    # 限制历史消息
    max_history:int
    # 输出结果
    output: Optional[str] = None
    # 调试结果
    is_log:bool

"""
    这个是Trip规划的状态(是用Agent)
"""

class TripPlan(IState):
    # WebSocket连接实例
    ws_client: Optional[Any] = None
    # 输入配置(有三个一个是user，一个是rag，一个是input)
    input_config: dict
    # # 用户id
    # userid: str
    # # 对话id
    # chatid: str
    # # 输出结果
    # output: Optional[str] = None
    # 询问的具体信息
    user_info: Optional[list[dict]] = []
    # 询问的信息的总结
    info_summary: Optional[str] = None
    # 调试结果
    is_log: bool
    # 景点查询结果
    attractions: Optional[list] = []
    # 筛选后的景点
    filtered_attractions: Optional[list[dict]] = None
    # 总体总结
    overall_summary: Optional[str] = None
    # 中间询问的问题
    qus:Optional[str] = None
    # 询问的总结
    summary:Optional[str] = None
    # 询问信息提示词
    info_prompt:Optional[Runnable] = None
    # 调用工具提示词
    tool_prompt:Optional[Runnable] = None
    # 结果搭建提示词
    result_prompt:Optional[Runnable] = None
    # 城市名称
    city:Optional[str] = None
    # 游玩时间
    day:Optional[int] = None
    # 工具调用的信息
    tool_info:Optional[list[Union[dict, str]]] = []
    # plan计划
    plan: Optional[Union[UseTool, EndTool,Search]] = None
    # 日期
    date:Optional[str] = None

"""
    这是旅游修改的agent
"""

class TripChangeReactAgent(IState):
    # 输入的配置
    input_config:dict
    # 多轮调用的临时上下文
    intermediate_steps: List[dict] = []
    # 计划下一步的执行
    plan: Optional[Union[UseChangeTool, ChoicePlan,AskUser,Summary]] = None
    # 运行步骤
    step: int = 1

    # 输出(总结的内容)
    output: Optional[str] = None
    # 是否进行调试
    is_log:bool
    # 最大工具调用次数
    max_step:int = 10
    # 历史消息
    history: Optional[list] = []
    # 用户对话信息
    user_info: Optional[list] = []
    # 景点信息
    attractions: Optional[list] = []
    # websocket连接实例
    ws_client: Optional[Any] = None
    itemIds: list = []
