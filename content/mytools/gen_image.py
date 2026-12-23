import os.path
from content.mybackend import runtime_util as ru
from conn import gen_img
from utils.general_utils.download_utils import download_image
from base import config as cfg
#当我们需要一个不重复的字符串时，就可以使用uuid
import uuid
uuid.uuid4().hex  # 生成一个随机的UUID
def generate_image(prompt, image_size, ref_image_path=None):
    """
    生图工具，可以文生图，也可以图生图，图生图时要传ref_image_path(参考图像路径)
    :param prompt: 生图提示词
    :param image_size: 图像尺寸
    "1024x1024" (1:1)
    "960x1280" (3:4)
    "768x1024" (3:4)
    "720x1440" (1:2)
    "720x1280" (9:16)
    :param ref_image_path: 参考图像路径
    :return:
    """
    # 创建保存生图的目录
    dir = os.path.join(ru.get_thread_dir(), cfg.GENERATE_IMAGE_DIR)
    os.makedirs(dir, exist_ok=True)

    url = gen_img.generate_image(prompt,image_size,ref_image_path)
    image_url = os.path.join(ru.get_thread_dir(),cfg.GENERATE_IMAGE_DIR)
    out_path = os.path.join(image_url, f"{uuid.uuid4().hex}.png")
    #  下载图片
    download_image(url,out_path)
    return out_path