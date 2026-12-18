import asyncio
import uuid
import os
from urllib.parse import unquote
import uvicorn
from fastapi import FastAPI, UploadFile, File, HTTPException, Response, WebSocket, Request
from fastapi.responses import StreamingResponse, FileResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from fastapi.staticfiles import StaticFiles
import os, shutil, json
from typing import Union
# from fastapi.responses import FileResponse
from scipy.sparse import dia_array
import requests
import logging
from ..sql.UseSQL import search_sim_by_id, search_detail_by_id, search_personality_by_id
from ..server.ServerFunction import *
from ..server.Websocket import ws_instances, MyWebsocket
from ..model.Clustering import haversine,normalize_dict_values
logger = logging.getLogger(__name__)
from pydantic import BaseModel

class User(BaseModel):
    latitude: float
    longitude: float
    userid:int

data_dir_name = "data"
active_tasks = {}
result_dir_name = "result"
app = FastAPI()


app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


async def run_agent_task(ws: MyWebsocket, task_id):
    """
    在后台运行Agent任务，并使用信号量控制并发
    """
    try:
        logger.info(f"任务 {task_id} 开始执行")
        await ws.connect()
        await ws.websocket.wait_closed()
        logger.info(f"任务 {task_id} 执行完成")
    except Exception as e:
        logger.error(f"任务 {task_id} 执行失败: {str(e)}")
    finally:
        active_tasks.pop(task_id, None)


@app.api_route("/trip_plan", methods=["GET", "POST"])
async def trip_plan(request: Request, data: str = None):
    try:
        ws_url = None

        if request.method == "POST":
            content_type = request.headers.get("content-type", "")

            if "application/json" in content_type:
                body = await request.json()
                ws_url = body.get("ws_url") or body.get("data")
            else:
                body = await request.body()
                ws_url = body.decode('utf-8').strip()
        else:
            ws_url = data

        if not ws_url:
            raise HTTPException(status_code=400, detail="缺少必需的 'ws_url' 或 'data' 参数")

        task_id = str(uuid.uuid4())

        ws = MyWebsocket(ws_url)

        task = asyncio.create_task(run_agent_task(ws, task_id))
        active_tasks[task_id] = task

        return {
            "status": "success",
            "message": "请求已成功接收并且进行处理",
            "task_id": task_id
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"启动失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"启动失败: {str(e)}")
@app.post("/friends/nearby")
def nearby_friends(request: Request,user: User):
    """
    获取附近的好友
    """
    latitude, longitude = user.latitude, user.longitude
    print("请求参数：", latitude, longitude, user.userid)
    try:
        # token = request.headers.get("Authorization")
        userid = user.userid
        sims = search_sim_by_id(userid)

        keys = list(sims.keys())
        
        # 如果没有找到相似用户，直接返回空列表
        if not keys:
            return {"code":200,"message":"success","data":[]}
        
        details = search_detail_by_id(keys)
        personalities = search_personality_by_id(keys)
        ip_distance = dict()
        for key,value in details.items():
            lat = float(value["latitude"])
            lon = float(value["longitude"])
            ip_distance[key] = haversine(latitude, longitude, lat, lon)
        ip_distance = normalize_dict_values(ip_distance)
        data = list()
        for key in keys:
            # 确保 key 存在于所有字典中
            if key not in details or key not in personalities:
                continue
            data.append({
                "id": key,
                "name": details[key]["name"],
                "age": details[key]["age"],
                "gender":details[key]["gender"],
                "bio": details[key]["bio"],
                "avatar": details[key]["avatar"],
                "personality": personalities[key],
                "similarity": sims[key],
                "distanceKm": ip_distance.get(key, 0),
                "ipDistance": ip_distance.get(key, 0),
                "personalityScores": personalities[key]
            })
        return {"code":200,"message":"success","data":data}
    except Exception as e:
        import traceback
        error_trace = traceback.format_exc()
        print(f"Error in nearby_friends: {str(e)}")
        print(f"Traceback:\n{error_trace}")
        return {"code":400,"message":f"{str(e)}\n{error_trace}","data":None}

# @app.get("/updata")
# def update_rag_personality(data: str):
# if __name__ == "__main__":
#     uvicorn.run(app, host="0.0.0.0", port=9100)
