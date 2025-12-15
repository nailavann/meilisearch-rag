import logging
from bs4 import BeautifulSoup
from typing import List, Dict, Any, Optional
import httpx
from core.config import config

logger = logging.getLogger(__name__)


def _html_to_text(html_str: str) -> str:
    if not html_str:
        return ''
    soup = BeautifulSoup(html_str, 'lxml')
    for tag in soup(['script', 'style']):
        tag.decompose()
    return soup.get_text(' ', strip=True)


def build_query(categories: Optional[List[str]] = None, size: int = 1000) -> Dict[str, Any]:
    cats = categories or config.DEFAULT_CATEGORIES
    return {
        "query": {
            "bool": {
                "must": [
                    {"terms": {"terms.category.slug": cats}}
                ]
            }
        },
        "sort": [{"post_date": {"order": "desc"}}],
        "size": size,
    }


def fetch_documents(categories: Optional[List[str]] = None, size: int = 1000, timeout: int = 30) -> List[Dict[str, Any]]:
    query = build_query(categories, size)
    headers = {"Content-Type": "application/json"}
    
    if not config.ELASTIC_URL:
        raise ValueError("ELASTIC_URL environment variable is not set")
        
    with httpx.Client(timeout=timeout) as client:
        resp = client.post(config.ELASTIC_URL, headers=headers, json=query)
        resp.raise_for_status()
        data = resp.json()

    hits = data.get('hits', {}).get('hits', [])
    results: List[Dict[str, Any]] = []
    for h in hits:
        src = h.get('_source', {})
        post_id = src.get('post_id') or src.get('id') or h.get('_id')
        post_title = src.get('post_title') or src.get('title')
        post_content = src.get('post_content_filtered') or src.get('content') or src.get('body')

        if not post_id or not (post_title or post_content):
            continue

        cleaned = _html_to_text(post_content or '')
        cleaned = cleaned.replace('\r\n', '\n').replace('\r', '\n')

        results.append({
            'id': str(post_id),
            'title': post_title or '',
            'content': cleaned
        })

    return results
