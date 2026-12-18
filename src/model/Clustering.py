from time import sleep

import numpy as np
from sklearn.cluster import KMeans
import matplotlib.pyplot as plt
from matplotlib import font_manager
import os
import json
import requests
from  xml.etree.ElementTree import *

def get_distance(x, y):
    """
    调用天地图的api获得距离
    :param x:str "经度,维度"
    :param y:str "经度,维度"
    :return x与y的驾车距离
    """
    url = "http://api.tianditu.gov.cn/drive"
    key = "83ae3c98f949a92603e1ca608a7fccda"

    post_str = json.dumps({
        "orig": x.strip(),
        "dest": y.strip(),
        "style": "1",
    })
    params = {
        "postStr": post_str,
        "tk": key,
        "type": "query"
    }
    try:
        response = requests.get(url=url, params=params, timeout=10)
        sleep(0.3)
        response.raise_for_status()

        # 解析 XML 响应
        root = fromstring(response.text)

        # 提取距离
        distance_elem = root.find('distance')
        if distance_elem is not None and distance_elem.text:
            distance_km = float(distance_elem.text)
            # 转换为米
            distance_m = float(distance_km * 1000)

            return distance_m
        else:
            print("未找到距离信息")
            return -1

    except ParseError as e:
        print(f"XML 解析错误: {e}")
        return -1
    except Exception as e:
        print(f"请求失败: {e}")
        return -1

def haversine(lat1, lon1, lat2, lon2):
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    a = np.sin(dlat / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin(dlon / 2) ** 2
    c = 2 * np.arctan2(np.sqrt(a), np.sqrt(1 - a))
    dist_km = 6371 * c
    return dist_km

def manual_spectral_clustering_geo(x, n_clusters=3, k_neighbors=3):
    """
    针对经纬度数据优化的谱聚类（使用局部缩放改进）
    :param x: 二维数组（n*2），格式为 [纬度, 经度]
    :param n_clusters: 簇的个数即天数
    :param k_neighbors: 用于计算局部缩放参数 sigma 的邻居数量
    """
    index = 0
    if isinstance(x, list):
        x = np.array(x)

    n_samples = x.shape[0]

    # 构建距离矩阵
    dist_matrix = np.zeros((n_samples, n_samples))


    for i in range(n_samples):
        for j in range(i + 1, n_samples):
            index += 1
            # 天地图需要 "经度,纬度"
            coord_i = f"{x[i, 1]},{x[i, 0]}"
            coord_j = f"{x[j, 1]},{x[j, 0]}"
            # distance = get_distance(coord_i, coord_j)
            #
            # if distance > 0:
            #     dist_km = distance / 1000.0
            # else:
                # Haversine 公式
            dist_km = haversine(np.radians(x[i, 0]), np.radians(x[i, 1]),np.radians(x[j, 0]), np.radians(x[j, 1]))


            dist_matrix[i][j] = dist_km
            dist_matrix[j][i] = dist_km

    # 计算局部缩放参数 sigma_i
    # sigma_i 定义为点 i 到其第 k 个最近邻居的距离
    # dist_matrix = density_based_transform(dist_matrix, k_neighbors)
    sigmas = np.zeros(n_samples)

    for i in range(n_samples):
        # 获取第 i 行的距离并排序
        distances = np.sort(dist_matrix[i, :])
        # 取第 k 个距离作为 sigma_i
        # 防止 k 越界
        k_idx = min(k_neighbors, n_samples - 1)
        sigmas[i] = distances[k_idx]

    # 防止除以零，给一个极小值
    sigmas = np.maximum(sigmas, 1e-5)

    # 构建相似度矩阵
    # W_ij = exp( -||xi - xj||^2 / (2 * sigma_i * sigma_j) )
    print("正在构建相似度矩阵...")
    w = np.zeros((n_samples, n_samples))

    for i in range(n_samples):
        for j in range(n_samples):
            if i == j:
                w[i, j] = 0
            else:
                dist_sq = dist_matrix[i, j] ** 2
                # sigma_i * sigma_j
                local_scale = sigmas[i] * sigmas[j]
                w[i, j] = np.exp(-dist_sq / (2 * local_scale))

    # 构建对称归一化拉普拉斯矩阵
    d_vec = np.sum(w, axis=1)
    # 处理度为0的情况
    d_vec = np.maximum(d_vec, 1e-10)
    d_inv_sqrt = np.diag(1.0 / np.sqrt(d_vec))

    i_mat = np.eye(n_samples)
    l_sym = i_mat - d_inv_sqrt @ w @ d_inv_sqrt

    # 特征分解
    eigenvalues, eigenvectors = np.linalg.eigh(l_sym)

    # 低维嵌入
    # 取最小的 n_clusters 个特征值对应的特征向量
    embedding_matrix = eigenvectors[:, :n_clusters]

    # kmeans聚类
    k_means = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
    lb = k_means.fit_predict(embedding_matrix)

    return lb, embedding_matrix

def manual_spectral_clustering_standard(x, n_clusters=3, sigma=10.0):
    """
    标准谱聚类（使用普通高斯核函数，不带局部缩放）
    :param x: 二维数组（n*2），格式为 [纬度, 经度]
    :param n_clusters: 簇的个数即天数
    :param sigma: 高斯核函数的带宽参数（固定值）
    """
    if isinstance(x, list):
        x = np.array(x)

    n_samples = x.shape[0]

    # 构建距离矩阵
    dist_matrix = np.zeros((n_samples, n_samples))

    for i in range(n_samples):
        for j in range(i + 1, n_samples):
            # Haversine 公式计算距离
            dist_km = haversine(np.radians(x[i, 0]), np.radians(x[i, 1]),
                               np.radians(x[j, 0]), np.radians(x[j, 1]))
            dist_matrix[i][j] = dist_km
            dist_matrix[j][i] = dist_km

    # 构建相似度矩阵（标准高斯核）
    # W_ij = exp( -||xi - xj||^2 / (2 * sigma^2) )
    print("正在构建标准相似度矩阵...")
    w = np.zeros((n_samples, n_samples))
    sigma_sq = sigma ** 2

    for i in range(n_samples):
        for j in range(n_samples):
            if i == j:
                w[i, j] = 0
            else:
                dist_sq = dist_matrix[i, j] ** 2
                w[i, j] = np.exp(-dist_sq / (2 * sigma_sq))

    # 构建对称归一化拉普拉斯矩阵
    d_vec = np.sum(w, axis=1)
    # 处理度为0的情况
    d_vec = np.maximum(d_vec, 1e-10)
    d_inv_sqrt = np.diag(1.0 / np.sqrt(d_vec))

    i_mat = np.eye(n_samples)
    l_sym = i_mat - d_inv_sqrt @ w @ d_inv_sqrt

    # 特征分解
    eigenvalues, eigenvectors = np.linalg.eigh(l_sym)

    # 低维嵌入
    # 取最小的 n_clusters 个特征值对应的特征向量
    embedding_matrix = eigenvectors[:, :n_clusters]

    # kmeans聚类
    k_means = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
    lb = k_means.fit_predict(embedding_matrix)

    return lb, embedding_matrix

def density_based_transform(dist_matrix, k, epsilon=1e-9):
    """
    基于密度的距离变换函数
    :param dist_matrix :输入的 n*n 对称距离矩阵 (二维数组)
    :param k :用于计算局部密度的邻居数量 (取聚类的类的个数)
    :param epsilon :防止除以零的微小数值 (默认1e-9)
    :return 变换后的 N*N 距离矩阵
    """

    # 获取点的数量
    n = dist_matrix.shape[0]
    # k = n//k
    # 计算每个点的局部密度半径 (r_i)
    # 我们定义 r_i 为点 i 到其第 k 个最近邻居的距离
    # 注意：距离矩阵对角线通常为0 (自己到自己)，排序后它是最小的
    r = np.zeros(n)

    for temp in range(n):
        # 取出第 i 行的所有距离
        row_distances = dist_matrix[temp, :]
        # 排序距离 (从小到大)
        sorted_distances = np.sort(row_distances)
        # 取第 k 个距离作为密度半径
        # 如果 k 大于 n-1，则取最大值
        k_idx = min(k, n - 1)
        r[temp] = sorted_distances[k_idx]

    # 利用 NumPy 的广播机制，将列向量 r 乘以 行向量 r
    # r[:, None] 变成 (N, 1)
    # r[None, :] 变成 (1, N)
    # 相乘后得到 (N, N) 的矩阵
    density_factors = np.dot(r[:, None], r[None, :])
    # 原始距离 / (r_i * r_j)
    new_dist_matrix = dist_matrix / (density_factors + epsilon)

    return new_dist_matrix


def normalize_dict_values(data_dict):
    # 获取字典中所有的值
    values = list(data_dict.values())

    # 计算最大值和最小值
    min_val = min(values)
    max_val = max(values)

    # 防止除以0
    if max_val == min_val:
        # 如果所有值相同，返回全0
        return {k: 0.0 for k in data_dict.keys()}

    normalized_dict = {
        k: round((v - min_val) / (max_val - min_val), 2)
        for k, v in data_dict.items()
    }

    return normalized_dict





