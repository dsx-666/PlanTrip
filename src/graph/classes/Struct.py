from pydantic import BaseModel, Field, RootModel
from typing import Union, Literal, Any


class Getinfo(BaseModel):

    status: Literal["collecting_info"] = "collecting_info"
    qus: str = Field(description="**必填** 向用户提出的具体追问，旨在收集完善旅游规划所需的关键缺失信息，并且需要给用户获取该信息的原因以及部分回答的例子")

class Stopinfo(BaseModel):
    status: Literal["finished"] = "finished"
    summary: str = Field(description="**必填** 对你所收集到的信息进行总结提炼")

# class UseTool(BaseModel):
#     status:Literal["use_tool"] = "use_tool"
#     params: dict = Field(description="**必填** 工具调用的参数，格式为 JSON")
# 告诉Pydantic 这个模型本身就是 Getinfo 或 Stopinfo 的联合体
class RouteDecision(RootModel[Union[Getinfo, Stopinfo]]):
    """决定下一步是追问信息还是结束行程"""
    pass

class Attraction(BaseModel):
    choice: list[str] = Field(description="**必填** 筛选的景点名称")
    add: list[str] = Field(description="**必填** 添加的景点名称")
    city: str = Field(description="**必填** 景点所在城市名称")
    day:int = Field(description="**必填** 游玩天数")
    date:str = Field(description="**必填** 游玩日期，格式为YYYY-mm-DD")

class UseTool(BaseModel):
    status: Literal["use_tool"] = "use_tool"
    fun_name: str = Field(description="**必填** 工具名称")
    params: dict = Field(description="**必填** 工具的参数，格式为 JSON")

class EndTool(BaseModel):
    status: Literal["end"] = "end"

class Search(BaseModel):
    status: Literal["search"] = "search"
    info:str = Field(description="**必填** 搜索信息得到的结果")



class AttractionInfo(BaseModel):
    info: list = Field(description="**必填** 景点信息，格式为 JSON")

class RouteToolDecision(RootModel[Union[UseTool, EndTool]]):
    """决定下一步是追问信息还是结束行程"""
    pass

class UseChangeTool(BaseModel):
    status: Literal["use_tool"] = "use_tool"
    fun_name: str = Field(description="**必填** 工具名称")
    params: dict = Field(description="**必填** 工具的参数，格式为 JSON")
    obs:str = Field(description="**必填** 调用工具的目的")



class ChoicePlan(BaseModel):
    status: Literal["choice"] = "choice"
    name:list = Field(description="**必填** 景点名称")
    location: list = Field(description="**必填** 景点位置，格式为 纬度,经度")
    suggestion: list = Field(description="**必填** 景点游玩建议，格式为 JSON")
    date:str = Field(description="**必填** 景点游玩时间，格式为 YYYY-mm-DD")
    day:int = Field(description="**必填** 景点游玩的天数")

class Summary(BaseModel):
    status: Literal["summary"] = "summary"
    summary: str = Field(description="**必填** 调整后旅游规划的总结")

class AskUser(BaseModel):
    status: Literal["ask_user"] = "ask_user"
    qus: str = Field(description="**必填** 向用户提出的具体追问，旨在收集完善旅游规划所需关键缺失信息")

class GetCity(BaseModel):
    city: str = Field(description="**必填** 景点所在城市名称")

class RouteChangeDecision(RootModel[Union[UseChangeTool, ChoicePlan,AskUser,Summary]]):
    """决定下一步是追问信息还是结束行程"""
    pass