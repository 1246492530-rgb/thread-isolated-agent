from deepagents import create_deep_agent
from deepagents.middleware import SkillsMiddleware

from conn.llm import get_llm
from base import config as cfg

from content.mytools import globle_tools as gt,read_doc_tools as rdt,write_doc_tools as wt,vlm_tool as vl,gen_image as gi
from content.middleware import file_middle as fm, minio_middle as mm,rate_limit_middle as rlm,excute_middle
from content.mybackend import runtime_util as ru
from content.mcps import traliy_search as ts, excel_mcp as em
from content.subagents import excel_agent



class AllAgent():
    def __init__(self):
        prompt = f'''
                你是一个通用智能体，
                回答用户用中文。
                {'做excel相关任务必须委托给excel-agent子代理，绝对不要自己用run_command或write_file创建excel文件。' if cfg.USE_EXCEL else ''}
                {cfg.USER_UPLOAD_PATH}文件夹是用户上传文件的文件夹, 不要在这个文件夹下创建新文件。
                读取ppt,doc,xls,pdf等文件时优先使用get_file_content工具。
                如果要写word或者pdf之类的可以先写md，然后通过convert_file工具转换。
                如果要做图文，也是先做md, 然后通过convert_file工具转场成pdf,
                如果要搜新闻，用get_current_time工具确认一下当前的日子

                '''
        # 使用 my_backend（线程隔离）加载技能，依赖 FileMiddle 先把技能复制到线程目录
        skills_mw = SkillsMiddleware(backend=ru.my_backend, sources=[cfg.SKILLS_DIR])

        self.agent = create_deep_agent(
            model=get_llm(),
            tools=self.my_tools(),
            # FileMiddle 必须在 skills_mw 之前，确保技能已复制到线程目录再被加载
            middleware=self.my_middles()+[skills_mw],
            # skills=[cfg.SKILLS_DIR],
            system_prompt=prompt,
            subagents=self.get_subagents(),
            backend=ru.my_backend,
        )
    def get_subagents(self):
        if cfg.USE_EXCEL:
            return [excel_agent.get_agent()]
        else:
            return []

    def my_tools(self):
        return [gt.get_current_time,
                gt.run_command,
                rdt.get_file_content,
                wt.convert_file,
                vl.read_image,
                gi.generate_image,
                ]+ts.get_tools()

    def my_middles(self):
        return [fm.FileMiddle(), mm.MinioMiddle(), rlm.anti_rate_limit,excute_middle.ExecuteMiddle()]

if __name__ == '__main__':
    import asyncio
    from utils.langchain_utils import stream_util as su

    agent = AllAgent().agent


    async def main():
        while 1:
            user_input = input("请输入你的问题：")
            if user_input == "exit":
                break
            await su.steam_both(agent, user_input)


    asyncio.run(main())