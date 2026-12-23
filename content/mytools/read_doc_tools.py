from utils.doc_utils import markitdown_utils
from langchain.tools import tool

@ tool
def get_file_content(filepath):# filepath不与langchain本身的文件管理工具中的file_path同名
    """
    阅读文件的工具，支持ppt,doc,xls,pdf
    :param filepath: 文件地址
    :return: str 文件内容
    """
    result = markitdown_utils.get_file_content(filepath)
    return result