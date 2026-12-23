import pypandoc
from utils.general_utils import globle_utils as gu
from base import config as cfg
from content.mybackend import runtime_util as ru

EXT_TO_PANDOC_FORMAT = {
    'txt': 'markdown',
    'md': 'markdown',
    'html': 'html',
    'htm': 'html',
    'docx': 'docx',
    'odt': 'odt',
    'rst': 'rst',
    'latex': 'latex',
    'tex': 'latex',
    'epub': 'epub',
    'pptx': 'pptx',
    'xlsx': 'xlsx',
    'csv': 'csv',
    'tsv': 'tsv',
    'json': 'json',
    'xml': 'xml',
    'rtf': 'rtf',
    'org': 'org',
    'textile': 'textile',
    'ipynb': 'ipynb',
    'typst': 'typst',
}

EXT_TO_OUTPUT_FORMAT = {
    'txt': 'plain',
    'md': 'markdown',
    'html': 'html',
    'docx': 'docx',
    'odt': 'odt',
    'rst': 'rst',
    'latex': 'latex',
    'epub': 'epub',
    'pptx': 'pptx',
    'json': 'json',
    'xml': 'xml',
    'rtf': 'rtf',
    'ipynb': 'ipynb',
    'typst': 'typst',
    'pdf': 'pdf',
}

def convert_file(filepath, output_format):
    """
    转换文件格式。
    支持的输入格式(扩展名): md, txt, html, docx, odt, rst, latex, epub, pptx, xlsx, csv, tsv, json, xml, rtf, ipynb, typst
    支持的输出格式(扩展名): md, txt, html, docx, odt, rst, latex, epub, pptx, json, xml, rtf, ipynb, typst, pdf
    注意: 不支持pdf作为输入格式，读取pdf请使用get_file_content工具
    :param:
        filepath: 输入文件路径
        output_format: 输出格式 (如: 'html', 'pdf', 'docx', 'md', 'txt')
    :return 输出文件路径
    """
    input_ext = filepath.split('.')[-1].lower()
    output_format = output_format.lower().lstrip('.')

    if input_ext not in EXT_TO_PANDOC_FORMAT:
        return f"不支持将 {input_ext} 作为输入格式。如需读取pdf请使用get_file_content工具。支持的输入格式：{', '.join(sorted(EXT_TO_PANDOC_FORMAT.keys()))}"

    if output_format not in EXT_TO_OUTPUT_FORMAT:
        return f"不支持输出为 {output_format} 格式。支持的输出格式：{', '.join(sorted(EXT_TO_OUTPUT_FORMAT.keys()))}"

    input_format = EXT_TO_PANDOC_FORMAT[input_ext]
    pandoc_output_format = EXT_TO_OUTPUT_FORMAT[output_format]

    output_file = filepath.rsplit('.', 1)[0] + '.' + output_format

    if output_format == 'pdf':
        if gu.get_platform() == 0:
            mainfont = 'mainfont=SimSun'
            cjkmainfont = 'CJKmainfont=SimSun'
        else:
            mainfont = 'mainfont=Noto Sans CJK SC'
            cjkmainfont = 'CJKmainfont=Noto Sans CJK SC'

        pypandoc.convert_file(
            filepath,
            pandoc_output_format,
            outputfile=output_file,
            format=input_format,
            extra_args=[
                '--pdf-engine=xelatex',
                '-V', mainfont,
                '--variable', cjkmainfont,
                '--resource-path', ru.get_thread_dir(),
            ],
        )
    else:
        pypandoc.convert_file(
            filepath,
            pandoc_output_format,
            outputfile=output_file,
            format=input_format,
        )

    return output_file
