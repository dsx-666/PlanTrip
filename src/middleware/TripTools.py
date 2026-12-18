import asyncio
from datetime import datetime
import json
import random
from time import sleep
from typing import Union

import requests
from bs4 import BeautifulSoup
from langchain.tools import tool
import re
from ..model.Clustering import manual_spectral_clustering_geo


def get_baidu_baike_summary(keyword):
    url = "https://baike.baidu.com/item/" + keyword
    try:
        response = requests.get(url, timeout=10)
        response.encoding = 'utf-8'

        # 简单的正则提取（百度百科的摘要通常在 <meta name="description" content="..."> 里，或者特定的 div 中）
        # 这里用一个简单的正则提取描述，实际使用中建议用 BeautifulSoup 解析更准确
        match = re.search(r'<meta name="description" content="([^"]+)"', response.text)
        if match:
            # 去除 HTML 标签
            import html
            summary = html.unescape(match.group(1))
            return summary
        else:
            return "未找到摘要，但页面访问成功。"

    except Exception as e:
        return f"访问失败: {e}"


def search_attraction(city: str, keywords: list[str]):
    """
    精确查询某一个景点的经纬度
    """
    print(keywords)

    valid_type_codes = {"180209","190401","160207","160206","160205","180400", "180300", "180304", "180306", "180307", "180308", "180309", "180310", "180303"}

    try:
        url = "http://api.tianditu.gov.cn/v2/search"
        key = "83ae3c98f949a92603e1ca608a7fccda"
        ans = list()
        for keyword in keywords:
            i = 0
            while True:
                post_str = json.dumps({
                    "specify": city,
                    "queryType": 12,
                    "keyWord": keyword,
                    "start": i*10,
                    "count": 10,
                    "mapBound": "-180,-90,180,90",
                    "show": 2
                })
                params = {
                    "postStr": post_str,
                    "tk": key,
                    "type": "query"
                }


                response = requests.get(url=url, params=params).json()
                sleep(0.3)
                # print(response)
                if "pois" not in response:
                    break

                if len(response["pois"]) == 0:
                    break

                pois_data = response["pois"]
                pd = False
                for data in pois_data:
                    if data.get("typeCode") in valid_type_codes:
                        ans.append({
                            "name": data["name"],
                            "location": data["lonlat"]
                        })
                        pd = True
                        break
                if pd:
                    break
                i += 1


        return ans
    except Exception as e:
        raise e


@tool
def get_view(city: str, num: int):
    """
    调用地图的api查询特定区域的景点以及景点信息（先进行查询再去筛选，所以你搜索景点的数量需要比你根据旅游天数筛选出来的景点数量要多很多）
    **注意这是返回前num个数据，你设置一样的num返回的数据是一样的**
    **如果说你觉得数据缺少你设置的num得比你得到的景点信息个数还要多**
    :param city 具体城市
    :param num 检索景点数量

    """
    print(city, num)
    try:
        # 接口地址
        url = "http://api.tianditu.gov.cn/v2/search"
        key = "83ae3c98f949a92603e1ca608a7fccda"
        cot = num // 10
        mod = num % 10
        datas = list()
        result = list()
        for i in range(cot):
            post_str = json.dumps({
                "specify": city,
                "queryType": 13,
                "mapBound": "-180,-90,180,90",
                "dataTypes": "180400",
                "start": i * 10,
                "count": 10
            })
            params = {
                "postStr": post_str,
                "tk": key,
                "type": "query"
            }
            response = requests.get(url=url, params=params).json()

            if "pois" not in response:
                continue

            if not response["pois"]:
                continue

            datas += response["pois"]

        if mod != 0:
            post_str = json.dumps({
                "specify": city,
                "queryType": 13,
                "mapBound": "-180,-90,180,90",
                "dataTypes": "180400",
                "start": cot * 10,
                "count": mod,
            })
            params = {
                "postStr": post_str,
                "tk": key,
                "type": "query"
            }
            response = requests.get(url=url, params=params).json()

            if "pois" not in response:
                pass
            elif response["pois"]:
                datas += response["pois"]

        for data in datas:
            result.append(
                {"name": data["name"], "location": data["lonlat"]}
            )


        return result
    except Exception as e:
        raise e


def plan_trip(cities:list[dict],day:int):
    """
    用谱聚类来进行规划
    :param cities：城市内容包括介绍以及经纬度
    :param day 游玩天数

    """
    try:
        temp_data = list()
        temp_name = list()
        for city in cities:
            lonlat = [float(data) for data in city["location"].split(",")]
            temp_data.append([lonlat[1], lonlat[0]])
            temp_name.append(city["name"])
        print(temp_data)
        labels, _ = manual_spectral_clustering_geo(temp_data, day)
        for i in range(len(cities)):
            cities[i]["day"] = int(labels[i])
    except Exception as e:
        raise e
    # return cities

from ddgs import DDGS


@tool
def search_attraction_by_location( num:int,r:str,point_location:str)->Union[str,list]:
    """
    根据经纬度进行搜索**注意如果说查询数量两个一样的话返回的结果是一样的，如果说你没有收到下一次调用该工具num必须比之前多**
    还有需要注意的是如果说用户的经纬度不在当地的话随机应变，返回用户最近的适合用户的地点
    如果说没有获取想要的数据请增加num来获取更多数据
    :param num:查询数量
    :param r:搜索半径  单位:米 （10公里内） 该参数是字符串格式如 "1500"
    :param point_location:	中心点，经纬度坐标如 该参数是字符串格式如 "116.48016,39.93136"(**注意经度在前，纬度在后**)
    :return:返回一个列表或者字符串即得到风景名胜地点的信息（景点名称以及经纬度）或者保存信息

    """
    first = point_location
    if isinstance(r, int):
        r = str(r)
    if isinstance(point_location, list):
        point_location = point_location[0] + "," + point_location[1]
    try:
        valid_type_codes = {"180209","190401","160207","160206","160205","180400", "180300", "180304", "180306", "180307", "180308", "180309", "180310", "180303"}

        url = "http://api.tianditu.gov.cn/v2/search"
        key = "83ae3c98f949a92603e1ca608a7fccda"
        cot = num // 10
        mod = num % 10
        ans = list()
        i = 0
        while True:
            post_str = json.dumps({
                "keyWord": "风景名胜",
                "queryType": 3,
                "pointLonlat":point_location,
                "queryRadius": r,
                "dataTypes": "180400",
                "start": i * 10,
                "count": 10,
                "show": 2
            })
            params = {
                "postStr": post_str,
                "tk": key,
                "type": "query"
            }
            response = requests.get(url=url, params=params).json()
            print( response)
            sleep(0.3)
            if "pois" not in response:
                break

            if len(response["pois"]) == 0:
                break
            pois_data = response["pois"]

            for data in pois_data:
                if data.get("typeCode") in valid_type_codes:
                    ans.append({
                        "name": data["name"],
                        "location": data["lonlat"]
                    })
            if len(ans) > num:
                break
            i+=1
        return ans
    except Exception as e:
        return f"工具调用失败{e}"
@tool
def get_time():
    """
    获取当前时间，你在进行旅游规划动态调整的时候必需要获取时间，你才可以更好地决定用户当天可以玩多少个景点
    :return:返回当前时间
    """
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")
@tool
def search_weather(location:str)->Union[str,dict]:
    """
    查询天气
    :param location:经纬度 如 "116.48016,39.93136"
    :return:返回字典表示天气以及温度或者运行错误的保错信息
    """
    try:
        url = 'https://m26apy369h.re.qweatherapi.com/v7/weather/now'
        key = "a35da2af13ff45b08560c143817c0f14"
        params = {
            'location': location,
            'lang': "zh",
            'key': key
        }
        response = requests.get(url, params=params).json()
        ans = {"天气":f"{response['now']['text']}","温度":f"{response['now']['temp']}"}
        return ans

    except Exception as e:
        return f"工具调用失败{e}"


@tool
def calculate_distance_between_points(point1: str, point2: str) -> dict:
    """
    计算两个经纬度点之间的距离和驾车时间
    :param point1: "纬度,经度"
    :param point2: "纬度,经度"
    :return: {"distance_km": 距离，"duration_min": 时间}
    """
    try:
        from ..model.Clustering import get_distance

        lat1, lon1 = point1.split(",")
        lat2, lon2 = point2.split(",")

        # 转换为天地图需要的格式 "经度，纬度"
        coord1 = f"{lon1},{lat1}"
        coord2 = f"{lon2},{lat2}"

        distance_m = get_distance(coord1, coord2)

        if distance_m > 0:
            distance_km = round(distance_m / 1000, 2)
            # 估算驾车时间（假设平均速度 40km/h）
            duration_min = round((distance_km / 40) * 60, 1)
            return {
                "distance_km": distance_km,
                "duration_min": duration_min
            }
        return {"distance_km": -1, "duration_min": -1}
    except Exception as e:
        return {"error": str(e)}

tools = [get_view]
change_tools = [search_attraction_by_location,search_weather,get_time,calculate_distance_between_points]
if __name__ == '__main__':
    print(search_attraction_by_location.invoke({'num': 5, 'r': '5000', 'point_location': '114.29702,30.547'}))
