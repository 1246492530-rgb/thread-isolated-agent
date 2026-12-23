from langchain_openai import ChatOpenAI
from base import config as cfg

def get_llm():
    llm = ChatOpenAI(
        base_url=cfg.MODEL_API_BASE_URL,
        model=cfg.BASE_LLM,
        api_key=cfg.OPENAI_API_KEY
    )
    return llm
def get_vlm():
    vlm = ChatOpenAI(
        model=cfg.BASE_VLM,
        base_url = cfg.MODEL_API_BASE_URL,
    )
    return vlm
