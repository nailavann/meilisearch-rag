"""
Arama işlemleri için service sınıfı
"""
import logging
from typing import List, Dict, Any, Optional
from core.common import get_embedding, get_meili_client, get_llm_response
from core.config import config

logger = logging.getLogger(__name__)


class SearchService:
    def __init__(self):
        self.client = get_meili_client()
        self.index = self.client.index(config.INDEX_NAME)

    def search_documents(self, query: str, chat_context: str = "") -> Dict[str, Any]:
        if not query.strip():
            raise ValueError('Soru boş olamaz')

        try:
            query_vector = get_embedding(query)

            results = self.index.search(query, {
                'hybrid': {
                    'semanticRatio': config.SEMANTIC_RATIO,
                    'embedder': 'default',
                },
                'vector': query_vector,
                'limit': config.SEARCH_LIMIT,
                'attributesToRetrieve': ['title', 'content', 'original_post_id'],
                'showRankingScore': True,
            })

            hits = results.get('hits', [])
            filtered_hits = self._filter_by_score(hits)

            if not filtered_hits:
                llm_answer = get_llm_response(query, [], fallback_mode=True, chat_context=chat_context)
                return {
                    'answer': llm_answer,
                    'sources': []
                }

            display_sources = self._group_unique_sources(filtered_hits)
            llm_answer = get_llm_response(query, filtered_hits, chat_context=chat_context)

            return {
                'answer': llm_answer,
                'sources': display_sources
            }

        except Exception as e:
            logger.error(f"Arama hatası: {e}")
            raise

    def _filter_by_score(self, hits: List[Dict]) -> List[Dict]:
        filtered_hits = []

        for hit in hits:
            score = hit.get('_rankingScore')
            if isinstance(score, (int, float)) and score >= config.SCORE_THRESHOLD:
                filtered_hits.append({
                    'title': hit.get('title'),
                    'content': hit.get('content'),
                    'original_post_id': hit.get('original_post_id'),
                    'score': round(score, 4),
                })

        return filtered_hits

    def _group_unique_sources(self, filtered_hits: List[Dict]) -> List[Dict]:
        unique_sources = {}

        for hit in filtered_hits:
            post_id = hit['original_post_id']
            if post_id not in unique_sources:
                unique_sources[post_id] = {
                    'title': hit['title'],
                    'score': hit['score'],
                    'original_post_id': post_id
                }

        return list(unique_sources.values())

    def health_check(self) -> Dict[str, Any]:
        try:
            health = self.client.health()
            return {
                'status': health.get('status', 'unknown'),
                'available': True
            }
        except Exception as e:
            logger.error(f"Meilisearch health check hatası: {e}")
            return {
                'status': 'error',
                'available': False,
                'error': str(e)
            }

    def get_stats(self) -> Dict[str, Any]:
        try:
            index_stats = self.index.get_stats()
            return {
                'index_name': config.INDEX_NAME,
                'document_count': getattr(index_stats, 'number_of_documents', 0),
            }
        except Exception as e:
            logger.error(f"Stats alma hatası: {e}")
            raise
