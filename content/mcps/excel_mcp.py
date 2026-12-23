from langchain_mcp_adapters.client import MultiServerMCPClient
import asyncio


def get_tools():
    # 1. 定义mcp服务地址
    client = MultiServerMCPClient(
        {
            "excel": {
                "command": "uvx",
                "args": ["excel-mcp-server", "stdio"],
                "transport": "stdio",
            }
        }
    )
    # 2. 得到mcp提供工具（兼容已有事件循环的情况）
    try:
        loop = asyncio.get_running_loop()
        # 已有事件循环时，用 nest_asyncio 或直接创建新线程执行
        import concurrent.futures
        with concurrent.futures.ThreadPoolExecutor() as pool:
            tools = pool.submit(asyncio.run, client.get_tools()).result()
    except RuntimeError:
        # 没有运行中的事件循环，直接调用
        tools = asyncio.run(client.get_tools())
    return tools