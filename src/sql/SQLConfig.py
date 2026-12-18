import psycopg2
from psycopg2 import OperationalError, ProgrammingError
from typing import List, Dict, Tuple, Optional
import json
SQL_HOST = "111778qb4bq84.vicp.fun"
SQL_PORT = 31049
SQL_PASSWORD = "123456"
DATABASES = "travel_project"
USER = "traveluser"
# 数据库连接配置
DB_CONFIG = {
    "host": SQL_HOST,
    "port": SQL_PORT,
    "user": USER,
    "password": SQL_PASSWORD,
    "database": DATABASES
}

def get_db_connection() -> Optional[psycopg2.extensions.connection]:
    """
    获取数据库连接对象
    :return: 数据库连接对象 | None
    """
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        conn.autocommit = True  # 自动提交事务，避免锁表
        conn.set_client_encoding('utf8')  # 确保中文注释正常显示
        return conn
    except OperationalError as e:
        return None

conn = get_db_connection()



