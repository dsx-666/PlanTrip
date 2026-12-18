import jwt
import psycopg2
from fastapi import HTTPException

# from ..model.Agent import agent_executor
# from ..chain.Chain import chain
# from ..llm_use_function.Function import list_data_sources
from ..llm_use_function.Function import summarize
from ..model.LLM import llm
import json
import requests
import os
import shutil
from ..sql.SQLConfig import conn
from concurrent.futures import ThreadPoolExecutor  # 多线程提速
from urllib.parse import urlparse
from langchain_core.messages import HumanMessage, AIMessage

domain = "http://11ou939nk8818.vicp.fun:39858"


def delete_result_folder():
    result_dir = os.path.join(os.getcwd(), "result")
    if os.path.exists(result_dir) and os.path.isdir(result_dir):
        shutil.rmtree(result_dir)



def download_file(file_url: str, save_name: str, save_dir):
    """
        从指定URL下载文件到本地
        :param file_url: 文件的网络URL
        :param save_name: 保存到本地的文件名
        :param save_dir: 保存目录
        :return: ture or false
    """
    try:
        # 发送GET请求下载文件
        response = requests.get(file_url, timeout=30)
        response.raise_for_status()

        # 拼接本地完整文件路径
        local_file_path = os.path.join(save_dir, save_name)
        os.makedirs(save_dir, exist_ok=True)
        # 写入文件
        with open(local_file_path, "wb") as f:
            f.write(response.content)
        return f"文件下载成功"

    except requests.exceptions.RequestException as e:
        # 捕获网络请求异常，返回具体错误信息
        return f"文件下载失败：{str(e)}"

def download_url():
    result_url_list = list()
    rag_url_list = list()
    result = "result"
    rag = "faiss_rag"
    result_abs = os.path.abspath(result)
    rag_abs = os.path.abspath(rag)
    for file_name in os.listdir(result_abs):
        # 拼接当前文件的完整请求
        file_full_path = os.path.join(result, file_name)
        if os.path.isfile(file_full_path):
            url = f"{domain}/download?dir_name={result}&file_name={file_name}"
            result_url_list.append(url)
    for file_name in os.listdir(rag_abs):
        # 拼接当前文件的完整请求
        file_full_path = os.path.join(rag, file_name)
        if os.path.isfile(file_full_path):
            url = f"{domain}/download?dir_name={rag}&file_name={file_name}"
            rag_url_list.append(url)
    return result_url_list, rag_url_list

def get_userid_from_token(token: str) -> int:
    """
    从 JWT token中获取userid，不进行签名和有效期验证
    :param token: JWT token字符串
    :return: userid
    """
    try:
        # 移除可能的Bearer前缀
        if token.startswith('Bearer '):
            token = token[7:]
        
        # 仅解码payload
        payload = jwt.decode(
            token,
            options={
                "verify_signature": False,
                "verify_exp": False
            },
            algorithms=["HS256"]  # 指定算法
        )
        user_id = payload.get('userID')
        if user_id is None:
            raise HTTPException(status_code=401, detail="Token中未找到userid")
        return int(user_id)  # 确保返回整数
    except jwt.exceptions.PyJWTError as e:
        # 捕获其他可能的解码错误，例如token格式不正确
        raise HTTPException(status_code=401, detail=f"无法解码Token: {str(e)}")
    except Exception as e:
        raise HTTPException(status_code=401, detail=f"Token处理错误: {str(e)}")



