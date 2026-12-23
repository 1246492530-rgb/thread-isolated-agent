from minio import Minio

client = Minio(
    "localhost:9000", # url
    access_key="minio", # 账户
    secret_key="minio123", # 密码
    secure=False # 目前无https域名，所以安全设置为false
)
# print(client.list_buckets())

# 创建bucket
def create_bucket(bucket_name):
    if not client.bucket_exists(bucket_name):
        client.make_bucket(bucket_name)


# 上传文件
def upload_file(bucket_name, object_name, file_path):
    """
    :param bucket_name: 桶名
    :param object_name: 对象名minio端
    :param file_path: 文件路径本地
    :return:
    """
    client.fput_object(bucket_name, object_name, file_path)

# 下载文件
def download_file(bucket_name, object_name, file_path):
    """
    :param bucket_name: 桶名
    :param object_name: 对象名minio端
    :param file_path: 文件路径本地
    :return:
    """
    client.fget_object(bucket_name, object_name, file_path)

# 删除文件
def delete_file(bucket_name, object_name):
    """
    :param bucket_name: 桶名
    :param object_name: 对象名minio端
    :return:
    """
    client.remove_object(bucket_name, object_name)

# 得到下载连接
def get_download_url(bucket_name, object_name):
    """
    :param bucket_name: 桶名
    :param object_name: 对象名minio端
    :return: 下载连接
    """
    return client.presigned_get_object(bucket_name, object_name)

# 上传文件并获取下载链接
def upload_file_and_get_download_url(bucket_name, object_name, file_path):
    """
    :param bucket_name: 桶名
    :param object_name: 对象名minio端
    :param file_path: 文件路径本地
    :return:
    """
    upload_file(bucket_name, object_name, file_path)
    return get_download_url(bucket_name, object_name)


if __name__ == '__main__':
    print(client.list_buckets())