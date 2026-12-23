import requests



def download_image(url,out_path):
    # 下载图片
    response = requests.get(url)
    with open(out_path, 'wb') as f:
        f.write(response.content)
