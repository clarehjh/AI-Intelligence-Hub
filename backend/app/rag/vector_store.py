"""
Description:
version:
Author: Huangjiahui
Date: 2026-11-22 16:00:15
LastEditors: Huangjiahui
LastEditTime: 2026-11-27 16:40:28
"""

from app.rag.es_client import es_client
from app.config import settings

INDEX_NAME = settings.ES_INDEX


def create_index():
    """创建新闻 Chunk 索引"""

    if es_client.indices.exists(index=INDEX_NAME):
        print(f"索引已存在：{INDEX_NAME}")
        return

    mapping = {
        "settings": {
            "number_of_shards": 1,
            "number_of_replicas": 0,
            "analysis": {"analyzer": {"news_analyzer": {"type": "standard"}}},
        },
        "mappings": {
            "properties": {
                "news_id": {"type": "integer"},
                "chunk_index": {"type": "integer"},
                "title": {"type": "text", "analyzer": "standard"},
                "content": {"type": "text", "analyzer": "standard"},
                "source": {"type": "keyword"},
                "source_category": {"type": "keyword"},
                "published_at": {"type": "date"},
                "url": {"type": "keyword"},
                "embedding": {
                    "type": "dense_vector",
                    "dims": 1024,
                    "index": True,
                    "similarity": "cosine",
                },
            }
        },
    }

    es_client.indices.create(index=INDEX_NAME, body=mapping)

    print(f"索引创建成功：{INDEX_NAME}")


from app.rag.es_client import es_client
from app.config import settings

INDEX_NAME = settings.ES_INDEX


def save_chunks(
    news_id: int,
    title: str,
    source: str,
    source_category: str,
    published_at: str | None,
    url: str,
    chunks: list[str],
    vectors: list[list[float]],
):
    """将新闻 Chunk 和对应向量批量写入 Elasticsearch"""

    if len(chunks) != len(vectors):
        raise ValueError("Chunk 数量和向量数量不一致")

    actions = []
    # zip() 会把两个列表中相同位置的元素配对。enumerate() 会在遍历时额外提供一个下标。[("人工智能技术正在快速发展。", [0.12, 0.35, 0.56])]
    for index, (chunk, vector) in enumerate(zip(chunks, vectors)):
        actions.append(
            {
                "_index": INDEX_NAME,
                "_id": f"{news_id}_{index}",
                "_source": {
                    "news_id": news_id,
                    "chunk_index": index,
                    "title": title,
                    "content": chunk,
                    "source": source,
                    "source_category": source_category,
                    "published_at": published_at,
                    "url": url,
                    "embedding": vector,
                },
            }
        )
        """
        bulk：Elasticsearch Python 客户端提供的批量写入工具。
        actions：刚才组装好的所有 Chunk 数据。
        """
    if actions:
        from elasticsearch.helpers import bulk

        bulk(es_client, actions)

    print(f"新闻 {news_id} 写入完成，共 {len(actions)} 个 Chunk")
