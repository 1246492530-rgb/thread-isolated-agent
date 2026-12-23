import os.path
from langchain.agents.middleware import AgentMiddleware
import subprocess
import re
from base import config as cfg
from content.mybackend import runtime_util as ru

def run_command(command: str):
    """
    运行终端命令
    :param command: 命令
    :return: 运行结果
    """
    # 在线程隔离目录下执行，避免命令操作到项目根目录
    cwd = ru.get_thread_dir()
    process = subprocess.Popen(command, shell=True, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    stdout, stderr = process.communicate()
    s = f'''
    正常输出：{stdout},
    错误输出：{stderr}
    '''
    return s

class ExecuteMiddle(AgentMiddleware):
    tools = [run_command]

    def change_file_path(self, filepath):
        # 1. 虚拟路径（/te/xxx/...）直接返回，不做任何转换
        if filepath.startswith(cfg.ROOT_PATH_AGENT + '/'):
            return filepath

        # 2. 普通路径：规范化后拼接线程目录
        filepath = os.path.normpath(filepath)
        if os.path.isabs(filepath):
            filepath = os.path.relpath(filepath, start=os.sep)
        tid = ru.get_thread_id()
        if filepath.startswith(tid + os.sep) or filepath == tid:
            filepath = filepath[len(tid) + 1:]
        result = os.path.join(ru.get_thread_dir(), filepath)
        # Windows上 os.path.join 会产生反斜杠，统一转为正斜杠
        # 避免 MCP server 收到 /te/xxx\file.xlsx 这种混合路径
        return result.replace('\\', '/')

    def get_path_from_command(self, command):
        """从 command 中提取所有需要转换的路径（.py 文件路径 + cd 目录路径）"""
        paths = []
        # 1. 匹配 .py 文件路径
        py_pattern = r'(?:[a-zA-Z]:)?[\\/]?(?:[^\\/:*?"<>|\s，。；：！？、,;:!?()\[\]{}]+[\\/])*[^\\/:*?"<>|\s，。；：！？、,;:!?()\[\]{}]+\.py(?=[\s，。；：！？、,;:!?()\[\]{}]|$)'
        paths.extend(re.findall(py_pattern, command))
        # 2. 匹配 cd 后面的绝对路径（Windows盘符开头 或 Unix /开头）
        cd_pattern = r'cd\s+([a-zA-Z]:[^\s\x22\x27&;|]+|/[^\s\x22\x27&;|]+)'
        paths.extend(re.findall(cd_pattern, command))
        return paths

    # wrap_tool_call的中间件
    # 如果包含root_dir，就消掉即可。
    async def awrap_tool_call(self,request,handler):
        # 1. 先识别出它是终端命令这个工具
        if request.tool_call.get('name') == 'run_command':
            # 2. 得到command参数
            command = request.tool_call['args'].get('command')
            # 3. 用正则把command参数中找到所有路径相关的字符串
            old_paths = self.get_path_from_command(command)
            for old_path in old_paths:
                # 4. 把路径字符串处理下加上 thread_dir
                new_path = self.change_file_path(old_path)
                # 5. 把原本command的字符串中的旧路径替换成新路径
                command = command.replace(old_path, new_path)
            if old_paths:
                # 6. 更新request里原本的command参数
                request.tool_call['args']['command'] = command

        response = await handler(request) # 调用工具
        return response


if __name__ == '__main__':
    pass