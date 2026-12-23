from typing import Dict

from deepagents.backends import FilesystemBackend
from langchain_core.runnables.config import var_child_runnable_config as vcrc
from deepagents.backends.protocol import BackendProtocol
from base import config as cfg
import os
import asyncio
import logging

_logger = logging.getLogger("AllAgent")

def get_thread_id():
    config = vcrc.get()
    if config: #配置不为空
        configurable = config.get('configurable')
        if configurable: # 配置不为空
            tid = configurable.get('thread_id','default')
            _logger.info(f'[runtime_util] get_thread_id: {tid}, configurable keys: {list(configurable.keys())}')
            return tid  # 返回 thread_id，如果不存在则返回 'default'
    _logger.info(f'[runtime_util] get_thread_id: config is None, returning "default"')
    return "default" # 返回默认值

# 得到动态根目录路径
def get_thread_dir():
    thread_id = get_thread_id()
    return f"{cfg.ROOT_PATH_AGENT}/{thread_id}"

# def my_backend_factory(tool_runtime):
#     return FilesystemBackend(root_dir=get_thread_dir(),virtual_mode=True)

class ThreadIsolatedBackend:
    """
    按 LangGraph thread_id 自动隔离的 Backend 代理。

    deepagents 0.7+ 要求 backend 必须是实例，移除了 factory。
    此类作为单例传入 create_deep_agent()，内部根据当前 thread_id
    路由到不同的 FilesystemBackend 实例，实现会话级文件隔离。
    """

    def __init__(
            self,
            base_dir: str = cfg.ROOT_PATH_AGENT,
            virtual_mode: bool = True
    ):
        self.base_dir = os.path.abspath(base_dir)
        self.virtual_mode = virtual_mode
        self._backends: Dict[str, FilesystemBackend] = {}


    async def _get_backend(self) -> FilesystemBackend:
        """懒加载：获取当前 thread 对应的 Backend 实例"""
        tid = get_thread_id()
        if tid not in self._backends:
            thread_dir = os.path.join(self.base_dir, tid)
            await asyncio.to_thread(os.makedirs, thread_dir, exist_ok=True)
            self._backends[tid] = await asyncio.to_thread(
                FilesystemBackend,
                root_dir=thread_dir,
                virtual_mode=self.virtual_mode
            )
        return self._backends[tid]


def _make_proxy(name: str):
    """生成代理方法，将调用转发给当前 thread 的 backend"""

    async def proxy(self: ThreadIsolatedBackend, *args, **kwargs):
        backend = await self._get_backend()
        return await getattr(backend, name)(*args, **kwargs)

    proxy.__name__ = name
    proxy.__qualname__ = f"ThreadIsolatedBackend.{name}"
    return proxy


# 关键：在类定义时就把 FilesystemBackend 的所有公共方法绑定上去
# 这样 deepagents 内部做 type(backend).delete 检查时才能通过
for _name in dir(FilesystemBackend):
    if _name.startswith('_'):
        continue
    _attr = getattr(FilesystemBackend, _name, None)
    if callable(_attr):
        setattr(ThreadIsolatedBackend, _name, _make_proxy(_name))

# 模块级单例，启动时创建（此时不涉及 thread_id）
my_backend = ThreadIsolatedBackend()



if __name__ == '__main__':
    print(get_thread_id())
