"""
Description:
version:
Author: Huangjiahui
Date: 2026-11-22 15:38:48
LastEditors: Huangjiahui
LastEditTime: 2026-11-22 15:39:03
"""

from langchain_text_splitters import RecursiveCharacterTextSplitter

# 创建文本切分器
text_splitter = RecursiveCharacterTextSplitter(
    chunk_size=800,
    chunk_overlap=100,
    separators=[
        "\n\n",
        "\n",
        "。",
        "！",
        "？",
        "；",
        "，",
        " ",
        "",
    ],
)


def split_text(text: str) -> list[str]:
    """将长文本切分成多个 Chunk"""

    if not text or not text.strip():
        return []

    chunks = text_splitter.split_text(text)

    return [chunk.strip() for chunk in chunks if chunk.strip()]
