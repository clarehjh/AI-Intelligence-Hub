字段 ES 类型 用途
news_id integer 关联原始新闻
chunk_index integer 片段顺序
title text 标题关键词检索
content text 正文 BM25 检索
source keyword 来源过滤
source_category keyword 新闻领域过滤
published_at date 时间范围过滤
url keyword 原文引用
embedding dense_vector 向量检索
