"""
Description:
version:
Author: Huangjiahui
Date: 2026-11-22 15:58:32
LastEditors: Huangjiahui
LastEditTime: 2026-11-22 15:58:50
"""

from elasticsearch import Elasticsearch

from app.config import settings

es_client = Elasticsearch(
    hosts=[settings.ES_HOST],
)


def check_es_connection() -> bool:
    """检查 Elasticsearch 是否连接成功"""
    return es_client.ping()
