"""
Description: 通用新闻采集器，支持 RSS 2.0 和 Atom
Version: 2.0
Author: Huangjiahui
Date: 2026-11-22
LastEditors: Huangjiahui
LastEditTime: 2026-11-22
"""

from urllib.parse import urljoin
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from scrapling.fetchers import Fetcher
from datetime import datetime
import requests
import re
from html import unescape
import os
# RSS / Atom 命名空间
ATOM_NAMESPACE = {"atom": "http://www.w3.org/2005/Atom"}

CONTENT_NAMESPACE = "{http://purl.org/rss/1.0/modules/content/}encoded"


def clean_rss_text(text: str) -> str:
    """清洗 RSS 中的 HTML 和特殊字符"""

    if not text:
        return ""

    # 去除 HTML 标签
    text = re.sub(r"<[^>]+>", " ", text)

    # 还原 HTML 实体
    text = unescape(text)

    # 合并多余空白
    text = re.sub(r"\s+", " ", text)

    return text.strip()


def discover_rss_url(url: str) -> str | None:
    """自动发现网站的 RSS / Atom 地址"""

    try:
        page = Fetcher.get(url)

        selectors = [
            'link[type="application/rss+xml"]::attr(href)',
            'link[type="application/atom+xml"]::attr(href)',
        ]

        for selector in selectors:
            rss_urls = page.css(selector).getall()

            if rss_urls:
                return urljoin(url, rss_urls[0])

        return None

    except Exception as e:
        print(f"发现 RSS 地址失败：{url}，错误：{e}")
        return None



def fetch_article_content(url: str) -> str:
    """使用 Jina Reader API 提取网页正文"""

    try:
        api_key = os.getenv("JINA_API_KEY")

        headers = {
            "Accept": "application/json",
        }

        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"

        response = requests.get(
            f"https://r.jina.ai/{url}",
            headers=headers,
            timeout=60,
        )

        if response.status_code == 401:
            print(
                f"Jina 认证失败，请检查 API Key：{url}，"
                f"响应：{response.text[:300]}"
            )
            return ""

        response.raise_for_status()

        result = response.json()
        data = result.get("data") or {}
        content = data.get("content", "")

        if not content:
            print(f"未提取到正文：{url}")
            return ""

        print(f"正文提取成功：{url}，长度：{len(content)}")

        return content.strip()

    except requests.RequestException as e:
        print(f"Jina Reader 请求失败：{url}，错误：{e}")
        return ""

    except (ValueError, AttributeError) as e:
        print(f"Jina Reader 响应解析失败：{url}，错误：{e}")
        return ""



def parse_atom_entry(item, rss_url: str) -> dict:
    """解析单条 Atom 新闻"""

    title = item.findtext(
        "atom:title",
        default="",
        namespaces=ATOM_NAMESPACE,
    )

    summary = item.findtext(
        "atom:summary",
        default="",
        namespaces=ATOM_NAMESPACE,
    )

    # 获取文章链接
    link = ""

    for link_element in item.findall(
        "atom:link",
        ATOM_NAMESPACE,
    ):
        rel = link_element.get("rel", "alternate")

        if rel == "alternate":
            link = link_element.get("href", "")
            break

    article_url = urljoin(rss_url, link)

    # 获取发布时间
    pub_date = item.findtext(
        "atom:published",
        namespaces=ATOM_NAMESPACE,
    ) or item.findtext(
        "atom:updated",
        namespaces=ATOM_NAMESPACE,
    )

    published_at = None

    if pub_date:
        try:
            published_at = datetime.fromisoformat(pub_date.replace("Z", "+00:00"))
        except ValueError:
            pass

    # 读取 Atom 自带正文
    content_element = item.find(
        "atom:content",
        ATOM_NAMESPACE,
    )

    article_content = ""

    if content_element is not None:
        # itertext 可以读取嵌套 XHTML 的文本
        article_content = "".join(content_element.itertext())

    article_content = clean_rss_text(article_content)

    # RSS 没有正文时，使用 Jina Reader
    if not article_content and article_url:
        article_content = fetch_article_content(article_url)

    return {
        "title": clean_rss_text(title),
        "url": article_url,
        "summary": clean_rss_text(summary),
        "published_at": published_at,
        "content": article_content,
        "content_type": "article",
    }


def parse_rss_item(item, rss_url: str) -> dict:
    """解析单条 RSS 2.0 新闻"""

    title = item.findtext("title", default="")
    link = item.findtext("link", default="")
    summary = item.findtext("description", default="")

    article_url = urljoin(rss_url, link.strip())

    # 获取 RSS 自带的完整正文
    content_element = item.find(CONTENT_NAMESPACE)

    article_content = content_element.text if content_element is not None else ""

    article_content = clean_rss_text(article_content)

    # 获取发布时间
    pub_date = item.findtext("pubDate")

    published_at = None

    if pub_date:
        try:
            published_at = parsedate_to_datetime(pub_date)
        except (TypeError, ValueError):
            pass

    # RSS 没有正文时，使用 Jina Reader
    if not article_content and article_url:
        article_content = fetch_article_content(article_url)

    return {
        "title": clean_rss_text(title),
        "url": article_url,
        "summary": clean_rss_text(summary),
        "published_at": published_at,
        "content": article_content,
        "content_type": "article",
    }


def fetch_rss_news(rss_url: str) -> list[dict]:
    """获取 RSS / Atom 新闻列表"""

    try:
        response = Fetcher.get(rss_url)

        body = response.body

        # 统一转换为字符串
        if isinstance(body, bytes):
            body = body.decode(
                "utf-8",
                errors="replace",
            )

        # 判断是否误返回 HTML
        if body.lstrip().lower().startswith(("<!doctype html", "<html")):
            print(f"采集地址返回的是 HTML，不是 RSS：{rss_url}")
            return []

        root = ET.fromstring(body)

        news_list = []

        # 判断 Atom 格式
        if root.tag.endswith("feed"):

            items = root.findall(
                "atom:entry",
                ATOM_NAMESPACE,
            )

            for item in items:
                news = parse_atom_entry(
                    item,
                    rss_url,
                )

                news_list.append(news)

        else:
            # RSS 2.0 格式
            items = root.findall(".//item")

            for item in items:
                news = parse_rss_item(
                    item,
                    rss_url,
                )

                news_list.append(news)

        # 过滤没有标题或链接的数据
        news_list = [news for news in news_list if news["title"] and news["url"]]

        print(f"RSS 采集完成：{rss_url}，" f"获取 {len(news_list)} 条新闻")

        return news_list

    except ET.ParseError as e:
        print(f"RSS XML 解析失败：{rss_url}，错误：{e}")
        return []

    except Exception as e:
        print(f"RSS / Atom 新闻解析失败：{rss_url}，错误：{e}")
        return []


def fetch_source_news(
    url: str,
    source_type: str = "auto",
) -> list[dict]:
    """根据新闻来源类型选择采集方式"""

    # 自动发现 RSS
    if source_type == "auto":

        rss_url = discover_rss_url(url)

        if not rss_url:
            print(f"未发现 RSS：{url}")
            return []

        return fetch_rss_news(rss_url)

    # 指定 RSS 地址
    if source_type == "rss":
        return fetch_rss_news(url)

    print(f"暂不支持的采集类型：{source_type}")

    return []


def debug_website(url: str):
    """调试网站首页，查看标题和链接"""

    page = Fetcher.get(url)

    print("\n网页标题：")
    print(page.css("title::text").get())

    print("\n网页中的链接：")

    links = page.css("a")

    for link in links[:30]:
        title = link.css("::text").get()
        href = link.attrib.get("href", "")

        if title and href:
            print(title.strip(), href)


def inspect_article_page(url: str):
    """检查文章页面的 HTML 结构"""

    page = Fetcher.get(url)

    print("网页标题：", page.css("title::text").get())

    for selector in ["article", "h1", "h2", "h3"]:

        elements = page.css(selector)

        print(f"\n{selector} 数量：{len(elements)}")

        for element in elements[:10]:
            text = element.css("::text").getall()

            print(
                "文本：",
                " ".join(text).strip()[:150],
            )


if __name__ == "__main__":

    # 测试量子位 RSS
    test_url = "https://www.qbitai.com/feed"

    news_list = fetch_rss_news(test_url)

    print(f"\n成功获取 {len(news_list)} 条新闻")

    for news in news_list[:3]:

        print("\n--------------------")
        print("标题：", news["title"])
        print("链接：", news["url"])
        print("摘要：", news["summary"][:150])
        print("发布时间：", news["published_at"])
        print("正文长度：", len(news["content"]))
        print("正文预览：", news["content"][:500])
