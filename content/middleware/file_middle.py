import os
import os.path,asyncio
from typing import Callable, Any

from langchain.agents.middleware import AgentState,AgentMiddleware
from langchain.agents.middleware.types import StateT
from langchain.messages import ToolMessage
from langgraph.runtime import Runtime
from langgraph.typing import ContextT
from utils.doc_utils import os_utils as ou, base64_utils as bu
from base import config as cfg
from utils.general_utils.loggers import logger
from os.path import normpath as np
from uuid import uuid4
from content.mybackend import runtime_util as ru

class FileState(AgentState):
    before_paths:set
    upload_files:list

# 1.初始化
# 2.更新



# 内置文件工具（通过 backend 访问，需要虚拟路径 /xxx）
BACKEND_FILE_TOOLS = {'read_file', 'write_file', 'edit_file', 'delete'}


class FileMiddle(AgentMiddleware):

    state_schema = FileState

    async def abefore_agent(self, state, runtime):
        src = os.path.join('content', cfg.SKILLS_DIR)
        dst = os.path.join(ru.get_thread_dir(), cfg.SKILLS_DIR)
        await asyncio.to_thread(ou.copy_folder, src, dst)

        # 判断是否有上传的文件
        if state.get('upload_files'):
            dir = os.path.join(ru.get_thread_dir(), cfg.USER_UPLOAD_PATH)
            await asyncio.to_thread(os.makedirs, dir, exist_ok=True)  # 创建目录
            # 获取代表文件的数据
            for file in state['upload_files']:
                # 获取每个文件的base64字符串及文件名
                file_base64 = file['data']
                file_name = file['metadata']['filename']
                file_path = os.path.join(dir, file_name)
                # 解码并保存
                await asyncio.to_thread(bu.decode_file,file_base64, file_path)


    def before_model(self, state, runtime):

        # 把目录结构添加到上下文
        # 1.得到目录结构字符串
        thread_dir = ru.get_thread_dir()
        dir_str = ou.list_directory(path=thread_dir)
        # 剥离 /te/<tid> 前缀，避免 LLM 从目录结构中"记住"虚拟根路径
        dir_str = self._strip_root_from_str(dir_str, thread_dir, thread_dir.replace('\\', '/'))
        current_paths = ou.get_all_files(thread_dir)

        # before_paths的初始化
        # 如果state中的before_paths为空，就初始化
        # 第一次进来时它会为空，所以可以把当下的目录结构记录下来
        # first_flag = False
        # if not state.get('before_paths'):
        #     first_flag =True
        logger.info(f'before_paths:{state.get("before_paths")} current_paths:{current_paths}')
        # 做判断的位置(第一次进来时，before_paths为空，所以要记录下来，否则要判断目录结构是否改变)
        if (not state.get('before_paths')) or current_paths!=state['before_paths']:
            logger.info(f"[FileMiddle] 目录结构变化！注入目录上下文到LLM。变化前: {state.get('before_paths')}")
            logger.info(f"[FileMiddle] 变化后: {current_paths}")
            # 2.添加到上下文
            return {'messages':[ToolMessage(content=f'当前目录结构如下：\n{dir_str}',tool_call_id=uuid4().hex)],
                    'before_paths':current_paths} # 更新目录结构记录
        else:
            logger.debug(f"[FileMiddle] 目录结构未变化，跳过注入")
    def change_file_path(self, filepath, virtual=False):
        """
        转换文件路径。
        :param filepath: 原始路径
        :param virtual: True=返回虚拟路径（/xxx，供 backend 工具使用）
                        False=返回真实路径（/te/{tid}/xxx，供直接文件系统访问的工具使用）
        """
        thread_dir = ru.get_thread_dir()
        thread_dir_fwd = thread_dir.replace('\\', '/')
        filepath_fwd = filepath.replace('\\', '/')

        # 1. 如果路径已经以线程目录开头
        if filepath_fwd.startswith(thread_dir_fwd + '/'):
            if virtual:
                # 虚拟路径：剥离线程目录前缀 -> /skills/...
                return filepath_fwd[len(thread_dir_fwd):]
            else:
                # 真实路径：保持不变
                return filepath_fwd

        # 2. 如果已经是虚拟路径（以 / 开头但不是线程目录）
        if filepath_fwd.startswith('/') and not filepath_fwd.startswith(cfg.ROOT_PATH_AGENT + '/'):
            if virtual:
                return filepath_fwd
            else:
                # 真实路径：拼接线程目录
                return thread_dir_fwd + filepath_fwd

        # 3. 普通路径：规范化
        filepath = os.path.normpath(filepath)
        if os.path.isabs(filepath):
            filepath = os.path.relpath(filepath, start=os.sep)
        tid = ru.get_thread_id()
        if filepath.startswith(tid + os.sep) or filepath == tid:
            filepath = filepath[len(tid) + 1:]

        if virtual:
            # 虚拟路径：不加线程目录前缀
            virtual_path = filepath.replace('\\', '/')
            if not virtual_path.startswith('/'):
                virtual_path = '/' + virtual_path
            return virtual_path
        else:
            # 真实路径：拼接线程目录
            result = os.path.join(thread_dir, filepath)
            return result.replace('\\', '/')

    # 每次得到目录结构后，记录于某一个日志系统中，想要区分每次打印结构的追踪标识
    # wrap_tool_call的中间件
    # 检查文件路径是否包含root_dir
    # 如果包含 root_dir ,就消掉即可
    async def awrap_tool_call(self,request,handler ):
        tool_name = request.tool_call.get('name', '未知工具')
        tool_args = request.tool_call.get('args', {})
        logger.info(f"[FileMiddle] ========== 工具调用开始 ==========")
        logger.info(f"[FileMiddle] 工具名: {tool_name}")
        logger.info(f"[FileMiddle] 原始参数: {tool_args}")
        logger.info(f"[FileMiddle] 线程目录: {ru.get_thread_dir()}")
        # 在request里找到路径相关的参数
        # path_keys: 需要做完整路径转换的参数（相对路径->绝对路径）
        # pattern_keys: 只需要替换分隔符的参数（如 glob 的 pattern）
        path_keys = {'filepath', 'file_path', 'image_path', 'ref_image_path'}
        # 内置文件工具通过 backend 访问，需要虚拟路径；用户工具直接访问文件系统，需要真实路径
        is_backend_tool = tool_name in BACKEND_FILE_TOOLS
        matched_keys = []
        for arg_key in request.tool_call['args']:
            if arg_key in path_keys:
                old_val = request.tool_call['args'][arg_key]
                request.tool_call['args'][arg_key] = self.change_file_path(
                    request.tool_call['args'][arg_key],
                    virtual=is_backend_tool
                )
                new_val = request.tool_call['args'][arg_key]
                matched_keys.append(arg_key)
                logger.info(f"[FileMiddle] 路径转换: {arg_key}: '{old_val}' -> '{new_val}' (virtual={is_backend_tool})")

        if not matched_keys:
            logger.warning(f"[FileMiddle] 工具 '{tool_name}' 没有匹配到已知路径参数！实际参数key: {list(tool_args.keys())}")

        response = await handler(request) # 调用工具
        logger.info(f'[FileMiddle] 工具返回类型: {type(response).__name__}')
        # response可能是ToolMessage（正常）或Command（deepagents/langgraph返回）
        if type(response) == ToolMessage:
            logger.info(f'[FileMiddle] response.content类型: {type(response.content).__name__}, '
                        f'内容前500字符: {str(response.content)[:500]}')
            # 消掉虚拟根路径前缀 /te -> 去掉，让LLM看到相对路径
            # content可能是str（ls/glob等）或list[dict]（MCP工具返回格式）
            if response.content:
                root = ru.get_thread_dir()
                root_fwd = root.replace('\\', '/')  # 统一正斜杠用于匹配
                old_content = str(response.content)
                if type(response.content) is str:
                    response.content = self._strip_root_from_str(response.content, root, root_fwd)
                elif type(response.content) is list:
                    for item in response.content:
                        if isinstance(item, dict) and 'text' in item and type(item['text']) is str:
                            item['text'] = self._strip_root_from_str(item['text'], root, root_fwd)
                logger.info(f'[FileMiddle] 返回内容路径修正: {old_content} -> {str(response.content)}')
        else:
            # 非ToolMessage（如Command对象），记录属性供诊断
            attrs = {k: str(v)[:200] for k, v in vars(response).items() if not k.startswith('_')}
            logger.warning(f'[FileMiddle] 非ToolMessage返回，无法做路径替换！属性: {attrs}')
        logger.info(f"[FileMiddle] ========== 工具调用结束 ==========")
        return response

    @staticmethod
    def _strip_root_from_str(text: str, root: str, root_fwd: str) -> str:
        """从字符串中去掉 /te/{tid} 前缀，同时处理正斜杠和反斜杠"""
        # root = /te/abc (原始), root_fwd = /te/abc (正斜杠)
        for sep in ('/', '\\'):
            for r in (root, root_fwd):
                candidate = r + sep
                if candidate in text:
                    return text.replace(candidate, '')
        # 没有斜杠分隔符，直接替换（兜底）
        for r in set([root, root_fwd]):
            if r in text:
                return text.replace(r, '')
        return text


if __name__ == '__main__':
    fm = FileMiddle()
    p = fm.change_file_path('')