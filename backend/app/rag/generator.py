from openai import OpenAI
from openai.types.chat import ChatCompletionMessageParam
from app.config import settings
import re


def get_generation_client():
    if not settings.LLM_API_KEY:
        raise RuntimeError("未配置 LLM_API_KEY")

    return OpenAI(
        api_key=settings.LLM_API_KEY,
        base_url=settings.LLM_BASE_URL,
    )


def generate_answer(
    query: str,
    documents: list[dict],
) -> str:
    # 将检索到的 Chunk 整理成上下文
    context = "\n\n".join(
        [f"[{index + 1}]\n{item['content']}" for index, item in enumerate(documents)]
    )

    messages: list[ChatCompletionMessageParam] = [
        {
            "role": "system",
            "content": (
                "你是一个专业的 AI 情报分析助手。"
                "请严格根据提供的参考资料回答用户问题。"
                "如果资料中没有相关信息，请明确说明不知道，不要编造事实。"
                "引用资料时，必须使用参考资料中提供的编号，例如 [1]、[2]。"
                "禁止使用不存在的编号，禁止自行编造引用。"
                "回答中的每个事实性结论，都应该尽可能标注对应的资料编号。"
            ),
        },
        {
            "role": "user",
            "content": (
                f"参考资料：\n{context}\n\n"
                f"用户问题：{query}\n\n"
                "请根据参考资料回答，并在相关内容后标注资料编号，"
                "例如 [1]、[2]。"
            ),
        },
    ]

    response = get_generation_client().chat.completions.create(
        model=settings.LLM_MODEL,
        messages=messages,
        temperature=0.2,
    )

    return response.choices[0].message.content or ""


def extract_citation_ids(answer: str, document_count: int) -> list[int]:
    # 提取回答中所有 [数字] 格式的引用
    citation_ids = re.findall(r"\[(\d+)\]", answer)

    # 转换为整数，并过滤无效编号、去重
    valid_ids = sorted(
        {int(item) for item in citation_ids if 1 <= int(item) <= document_count}
    )

    return valid_ids
