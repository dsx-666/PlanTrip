import os
from typing import *
from pydantic import SecretStr
from ..classes.ModelClass import LLM


llm_class = LLM(
    base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
    api_key=SecretStr("sk-117942d451cb4f23ae6ad1e33c2d0e76"),
    model_name="qwen3.6-flash",
)
llm = llm_class.get_model()
