import asyncio
import json
import logging
from .UseWebsocket import use_agent
import websockets
from typing import Optional, Union,Any
from fastapi import FastAPI


# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class MyWebsocket:
    def __init__(self, ws_url: str,reconnect:int = 3) -> None:
        """
        初始化WebSocket客户端
        :param ws_url: 后端WS接口地址
        :param reconnect :重试连接的次数
        :return: None
        """

        self.ws_url: str = ws_url  # 后端WS地址
        self.websocket: Optional[Any] = None  # WS连接对象
        self.state = None
        self.reconnect = reconnect
        self.ping_task: Optional[asyncio.Task] = None  # 用于存储心跳任务
        self.running = False  # 控制任务运行状态
    # 建立WS连接
    async def _ping_loop(self):
        """
        每隔 30 秒发送一次包含时间地点的 Ping 消息
        """


        ping_data = "ping"


        while self.running:
            try:
                # 构造包含当前时间的 Ping 消息

                await self.send_message(ping_data)
                logger.info("已发送 Ping 心跳包")
                # res = await self.wait_response()
                # print(res)
            except (websockets.exceptions.ConnectionClosed, RuntimeError) as e:
                logger.warning(f"Ping 发送失败，连接可能已断开: {e}")
                self.running = False
                break

            # 等待 30 秒（非阻塞）
            await asyncio.sleep(20)

    async def connect(self) -> None:
        """
        建立与后端的WebSocket连接
        :return: None
        """
        url = f"{self.ws_url}"
        logger.info(f"正在尝试连接 WebSocket: {url}")
        try:
            index = self.reconnect
            while index > 0:
                try:
                    self.websocket = await websockets.connect(
                        uri = url,
                        open_timeout=10,
                        max_size=10 * 1024 * 1024
                    )
                    break
                except Exception as e:
                    logger.error(f"WebSocket 尝试连接失败: {e}")
                    index -= 1
                    if index == 0:
                        logger.error("重试之后连接失败")
                        raise
            logger.info("WebSocket 连接成功")
            self.running = True
            self.ping_task = asyncio.create_task(self._ping_loop())

            while self.running:
                try:
                    print("等待工作流触发消息...")
                    # 等待触发工作流的消息
                    res = await self.wait_response()
                    print(f"收到工作流触发消息: {res}")

                    # 执行 Agent 工作流
                    await use_agent(res, self)

                    print("工作流执行完成，等待下一次触发...")
                except websockets.exceptions.ConnectionClosed as e:
                    # 连接已关闭，退出循环
                    logger.warning(f"WebSocket 连接已关闭: {e}")
                    self.running = False
                    break

                except Exception as e:
                    logger.error(f"工作流执行异常: {e}")
                    # 发送错误状态，但保持连接
                    # 继续循环，等待下一次触发
                    raise e
        except websockets.exceptions.InvalidStatus as e:
            logger.error(f"WebSocket 握手失败: {e}")
            raise

    # 模型端发消息给后端（替代原print）
    async def send_message(self, message: Union[str, dict]) -> None:
        """
        模型端向后端发送消息
        :param message: 要发送的文本消息
        :return: None
        """
        if isinstance(message, dict):
            message = json.dumps(message, ensure_ascii=False)
        if self.websocket:
            await self.websocket.send(message)

    async def wait_response(self, timeout: int = 600, parse_json: bool = True) -> Union[dict, str, None]:
        """
        模型端等待后端推送的用户回复
        :param timeout: 超时时间，默认600秒
        :param parse_json: 是否自动解析JSON，默认True
        :return: 成功返回dict(解析后)或str(原始) | 超时返回"TIMEOUT" | 异常无返回（抛出）
        """
        if self.websocket:
            try:
                # 阻塞等待后端消息，超时600秒
                response: str = await asyncio.wait_for(self.websocket.recv(), timeout=timeout)
                if response == "TIMEOUT":
                    return response
                if response == "pong":
                    return "pong"
                # 如果需要，自动解析JSON
                print(response)
                if parse_json:
                    try:
                        ans = json.loads(response)
                        if ans.get("type") == "error":
                            await self.close()
                            raise RuntimeError(f"收到错误响应: {ans}")

                        return ans
                    except json.JSONDecodeError as e:
                        logger.warning(f"JSON解析失败，返回原始字符串: {e}")

                        return response
                else:
                    return response

            except asyncio.TimeoutError:
                return "TIMEOUT"
        # 规范抛出异常
        raise RuntimeError("websocket未开启")


    # 关闭连接
    async def close(self) -> None:
        """
        关闭WebSocket连接
        :return: None
        """
        self.running = False  # 停止 Ping 循环
        if self.websocket:
            await self.websocket.close()
            self.websocket = None
        # 等待 Ping 任务结束（优雅退出）
        if self.ping_task:
            await self.ping_task


ws_instances = {}

if __name__ == "__main__":
    asyncio.run(MyWebsocket("ws://mock.apifox.cn").connect())


