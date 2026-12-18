import logging
import sys
import time

from Agent_use.src.interfaces.StateABC import IState

# 设置 langchain 相关库的日志级别为 WARNING，减少冗余信息
logging.getLogger("langgraph").setLevel(logging.WARNING)
logging.getLogger("langchain_core").setLevel(logging.WARNING)
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("httpcore").setLevel(logging.WARNING)
logging.getLogger("urllib3").setLevel(logging.WARNING)
logging.getLogger("sentence_transformers").setLevel(logging.WARNING)
logging.getLogger("faiss").setLevel(logging.WARNING)
logging.getLogger("torch").setLevel(logging.WARNING)

# 获取根 logger 并清除所有处理器
root_logger = logging.getLogger()
root_logger.handlers.clear()

# 创建自定义的 PyCharm 风格格式器
class WhiteFormatter(logging.Formatter):
    """ PyCharm 风格的控制台日志格式器 """
    # RGB 颜色值：#BCBEC4 = (188, 190, 196) - 浅灰蓝色
    WHITE = "\033[38;2;188;190;196m"
    RESET = "\033[0m"
    
    def format(self, record):
        log_message = super().format(record)
        return f"{self.WHITE}{log_message}{self.RESET}"

# 自定义流式处理器，支持逐字打印
class TypewriterStreamHandler(logging.StreamHandler):
    """ 打字机效果的流式处理器 """
    import time
    
    def emit(self, record):
        try:
            msg = self.format(record)
            # 逐字打印
            for char in msg:
                self.stream.write(char)
                self.stream.flush()
                # time.sleep(0.00001)  # 控制打印速度，可调整
            self.stream.write('\n')
            self.stream.flush()
        except Exception:
            self.handleError(record)

# 添加打字机效果的处理器
handler = TypewriterStreamHandler(sys.stdout)
handler.setFormatter(WhiteFormatter("%(asctime)s - %(message)s", datefmt="%H:%M:%S"))
root_logger.addHandler(handler)
root_logger.setLevel(logging.INFO)

# 获取当前模块的 logger
logger = logging.getLogger(__name__)



def show_state_intermediate_steps(state:IState):
    """ 显示状态 """
    logger.info(f"当前状态：{state.intermediate_steps}")