import json
import numpy as np
from sklearn.metrics.pairwise import cosine_similarity
import psycopg2
from langchain_community.vectorstores import FAISS
from langchain_community.embeddings import OpenAIEmbeddings
from langchain.schema import Document
import os
from langchain.embeddings.base import Embeddings
import requests


from ..sql.SQLConfig import conn
from ..model.Agent import agent_class
from ..graph.classes.Struct import GetCity
from pymilvus import MilvusClient

client = MilvusClient(
    uri="http://192.168.142.128:19530",
    token="root:Milvus"
)
d_name = "rag"

from sentence_transformers import SentenceTransformer
import os


model_path = "text2vec-base-chinese"



model = SentenceTransformer(
    model_path,
    local_files_only=True,
    trust_remote_code=True
)


class My_Embeddings(Embeddings):
    def embed_documents(self, texts):
        return [np.array(vec, dtype=np.float32) for vec in model.encode(texts)]
    def embed_query(self, text):
        return np.array(model.encode([text])[0], dtype=np.float32)

emb = My_Embeddings()







def update_load_rag(data,personality,embeddings,city):
    if isinstance(personality,dict):
        personality = list(personality.values())
    temp = []
    try:
        temp.append(
            Document(
                page_content=data,
                metadata={"personality": personality, "city": city}
            )
        )
        faiss_index_path = "faiss_rag"
        vectorstore = FAISS.load_local(faiss_index_path, embeddings, allow_dangerous_deserialization=True)
        vectorstore.add_documents(temp)
        vectorstore.save_local("faiss_rag")
    except Exception as e:
        print("有错误，重新创建新的faiss")
        temp.append(
            Document(
                page_content=data,
                metadata={"personality": personality, "city": city}
            )
        )

        vectorstore = FAISS.from_documents(
            temp,
            embeddings
        )
        vectorstore.save_local("faiss_rag")

def chunk_save_data(datas,personality,embeddings):
    city = None
    for i in range(5):
        try:
            prompt = f"""
                    你需要根据一个旅游规划得到该旅游所在的测城市
                    旅游规划:{datas}
                    请返回json格式的内容：
                    {{
                        "city": "目标城市名称"
                    }}

                """
            temp_llm = agent_class.get_llm().with_structured_output(GetCity)
            ans = temp_llm.invoke(prompt)
            city = ans.city
            break
        except Exception as e:
            print("有错误，进行重试")
    if city is None:
        print("llm调用错误，不进行保存")
        return
    last = ""
    for data in datas:
        temp_str = last
        for i in range(len(data['name'])):
            temp_str += f"景点名称：{data['name'][i]}，经纬度：{data['location'][i]}，推荐理由以及建议：{data['suggestion'][i]}\n"
            if i == len(data['name']) - 1:
                last = f"景点名称：{data['name'][i]}，经纬度：{data['location'][i]}，推荐理由以及建议：{data['suggestion'][i]}\n"
        print(temp_str)
        update_load_rag(temp_str,personality,embeddings,city)

def use_rag(query,personality,embeddings,top_k):
    temp = []
    city = None
    
    # 尝试使用LLM提取城市
    for i in range(5):
        try:
            prompt = f"""
                你是一个旅游助手，需要从用户的查询中提取出目标城市名称。
                如果查询中没有明确的城市信息，请根据上下文推断最可能的城市。
                如果完全无法确定城市，请返回"未知"。
                
                用户查询: {query}
                请返回json格式的内容：
                {{
                    "city": "目标城市名称"
                }}
                请只返回城市名称，不要返回其他内容。
            """
            temp_llm = agent_class.get_llm().with_structured_output(GetCity)
            ans = temp_llm.invoke(prompt)
            city = ans.city
            if city and city != "未知":
                break
            else:
                city = None
        except Exception as e:
            print(f"LLM提取城市失败 (尝试 {i+1}/5): {e}")
            city = None

    
    if city is None:
        print("无法提取城市信息，返回空结果")
        return []
    
    print(f"提取到城市: {city}")
    
    try:
        faiss_index_path = "faiss_rag"
        vectorstore = FAISS.load_local(faiss_index_path, embeddings, allow_dangerous_deserialization=True)

        # 元数据过滤 + 向量检索
        # 我们首先通过 filter 锁定 city，然后检索出比 top_k 更多的候选项（例如 50 个）用于后续排序
        candidate_count = top_k * 10
        
        # FAISS 的 filter 函数接收的是 metadata 字典，不是 Document 对象
        mid_docs = vectorstore.similarity_search(
            query=query,
            k=candidate_count,
            filter=lambda metadata: metadata.get("city") == city
        )

        if not mid_docs:
            print(f"在城市 '{city}' 中未找到相关文档")
            return []

        print(f"找到 {len(mid_docs)} 个候选文档")
        
        # 根据 personality 进行重排序 (Re-ranking)
        ranked_docs = rank_documents_by_personality(mid_docs, personality, query, embeddings, top_k)

        return ranked_docs

    except Exception as e:
        print(f"RAG检索发生错误: {e}")
        import traceback
        traceback.print_exc()
        return []


def rank_documents_by_personality(docs, personality, query, embeddings, top_k):
    """
    docs: 候选文档列表 (来自向量检索的中间结果)
    personality: 用户个性列表，例如 [1, 3, 2, 1...]
    query: 用户原始查询文本
    embeddings: 嵌入模型
    top_k: 最终返回数量
    """

    # 用于存储包含有效 personality 数据的文档
    valid_docs = []
    # 用于存储对应的 personality 数值列表
    doc_personality_list = []

    for doc in docs:
        p_data = doc.metadata.get("personality")
        if isinstance(p_data, list):
            doc_personality_list.append(p_data)
            valid_docs.append(doc)
        elif isinstance(p_data, str):
            try:
                import ast
                p_list = ast.literal_eval(p_data)
                doc_personality_list.append(p_list)
                valid_docs.append(doc)
            except Exception:
                # 转换失败则跳过该文档
                continue
        else:
            # 数据类型不对，跳过
            continue

    # 如果没有找到任何包含有效 personality 的文档，直接返回原始列表的前 top_k 个
    if not valid_docs:
        print("警告: 没有找到包含有效个性数据的文档，返回原始检索结果")
        return docs[:top_k]

    # 将列表转换为 numpy 数组以进行向量化计算
    user_p_vec = np.array([personality])  # shape: (1, n)
    doc_p_vecs = np.array(doc_personality_list)  # shape: (m, n)

    # 计算用户个性与所有有效文档个性的余弦相似度
    p_scores = cosine_similarity(user_p_vec, doc_p_vecs)[0]  # shape: (m,)
    
    print(f"个性相似度分数: {p_scores}")

    # 获取按个性相似度降序排列的索引
    p_indices = np.argsort(p_scores)[::-1]

    mid_count = min(top_k , len(valid_docs))
    selected_indices = p_indices[:mid_count]
    # 根据索引从 valid_docs 中取出文档
    final_docs = [valid_docs[i] for i in selected_indices]
    
    print(f"重排序后返回 {len(final_docs)} 个文档")

    return final_docs



def creat_one_json_rag(dir_name):
    docs = list()
    for file_name in os.listdir(d_name):
        # 拼接文件的完整相对路径
        file_path = os.path.join(d_name, file_name)
        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        # print(data)
        for key, value in data.items():
            print(value)
            for item in value:
                content = f"""
                        问题: {item['problem']}，对应的SQL语句: {item['sql']}
                    """.strip()
                docs.append(
                    Document(
                        page_content=content,
                        metadata={"type": "query_sql"}
                    )
                )
# 读取文件为二进制字节流
def read_file_to_bytes(file_path):
    """读取文件内容为二进制字节流"""
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"文件 {file_path} 不存在")

    with open(file_path, "rb") as f:
        return f.read()



