from conn.llm import get_llm
from content.mcps import excel_mcp
from content.middleware import file_middle,rate_limit_middle
from utils.general_utils.loggers import logger

def get_agent():
    tools = excel_mcp.get_tools()
    logger.info(f'[excel_agent] 加载的MCP工具: {[t.name for t in tools]}')
    for t in tools:
        logger.info(f'[excel_agent] 工具 {t.name} 参数: {t.args_schema if hasattr(t, "args_schema") else "无schema"}')
    return {
        "name": "excel-agent",
        "description": "做excel相关的任务的助手",
        "system_prompt": "你是一个做excel相关的任务的助手。生成或保存文件时，始终使用根目录路径（如 excel_示例.xlsx），不要放到 skills/ 等子目录下。",
        "tools": tools,
        "model": get_llm(),
        "middleware": [file_middle.FileMiddle(), rate_limit_middle.anti_rate_limit]
    } # 可定义更多