from ddgs import DDGS

def search_web(query: str, max_results: int = 5):
    """
    使用 DuckDuckGo 进行网络搜索
    """
    try:
        with DDGS() as ddgs:
            results = list(ddgs.text(
                query,
                max_results=max_results,
                region='cn-zh',  # 设置为中国中文区域
                safesearch='off'  # 关闭安全搜索以获取更多结果
            ))
        return results
    except Exception as e:
        return f"搜索失败: {e}"

if __name__ == "__main__":
    result = search_web("南昌留园景点介绍")
    if isinstance(result, list):
        for i, item in enumerate(result, 1):
            print(f"{i}. {item.get('title', 'N/A')}")
            print(f"   链接: {item.get('href', 'N/A')}")
            print(f"   摘要: {item.get('body', 'N/A')[:100]}...")
            print()
    else:
        print(result)