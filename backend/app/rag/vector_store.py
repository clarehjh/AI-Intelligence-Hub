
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
            "analysis": {
                "analyzer": {
                    "news_analyzer": {
                        "type": "standard"
                    }
                }
            }
        },
        "mappings": {
            "properties": {
                "news_id": {
                    "type": "integer"
                },
                "chunk_index": {
                    "type": "integer"
                },
                "title": {
                    "type": "text",
                    "analyzer": "standard"
                },
                "content": {
                    "type": "text",
                    "analyzer": "standard"
                },
                "source": {
                    "type": "keyword"
                },
                "source_category": {
                    "type": "keyword"
                },
                "published_at": {
                    "type": "date"
                },
                "url": {
                    "type": "keyword"
                },
                "embedding": {
                    "type": "dense_vector",
                    "dims": 1024,
                    "index": True,
                    "similarity": "cosine"
                }
            }
        }
    }

    es_client.indices.create(
        index=INDEX_NAME,
        body=mapping
    )

    print(f"索引创建成功：{INDEX_NAME}")
