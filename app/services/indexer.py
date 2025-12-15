import re
import logging
from langchain_text_splitters import NLTKTextSplitter
import nltk
from services.content_fetcher import fetch_documents
from core.common import get_embedding, get_meili_client
from core.config import config

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

try:
    nltk.data.find('tokenizers/punkt_tab')
except LookupError:
    logger.info("NLTK punkt_tab tokenizer indiriliyor...")
    nltk.download('punkt_tab', quiet=True) 


def _preprocess_content(text: str) -> str:
    if not text:
        return ""
    
    text = re.split(r'\b(kaynak(?:lar|ça)?(?:\s+için)?)\s*:?', text, flags=re.IGNORECASE)[0]
    
    return text.strip()

def _split_with_langchain(text: str) -> list[str]:
    if not text:
        return []
    
    splitter = NLTKTextSplitter(
        chunk_size=config.CHUNK_SIZE,
        chunk_overlap=config.CHUNK_OVERLAP,
    )
    return splitter.split_text(text)

def _wait_task(client, task):
    uid = None
    if isinstance(task, dict):
        uid = task.get('uid') or task.get('taskUid')
    if uid is None:
        return
    try:
        client.wait_for_task(uid, timeout_in_ms=20000, interval_in_ms=50)
    except Exception as e:
        logger.error(f"GÖREV BAŞARISIZ OLDU (UID: {uid}): {e}")

def run():
    client = get_meili_client()
    index = client.index(config.INDEX_NAME)

    try:
        t = index.delete_all_documents()
        _wait_task(client, t)
        logger.info(f"✓ Önceki dokümanlar '{config.INDEX_NAME}' index'inden silindi")
    except Exception as e:
        logger.warning(f"Doküman silme hatası/yok: {e}")

    try:
        settings = {
            'embedders': {
                'default': {
                    'source': 'userProvided',
                    'dimensions': 1536,
                }
            },
            'searchableAttributes': ['title', 'content'],
            'filterableAttributes': ['original_post_id']
        }
        t = index.update_settings(settings)
        _wait_task(client, t)
        logger.info("✓ Meilisearch ayarları güncellendi (embedder + searchable + filterable)")
    except Exception as e:
        logger.error(f"Ayar güncelleme hatası: {e}")

    logger.info("✓ API'den dökümanlar çekiliyor...")
    data = fetch_documents(size=1000)

    logger.info("Parçalar (chunks) ve embedding'ler oluşturuluyor...")
    documents_to_index = []
    for doc in data:
        if not isinstance(doc, dict) or not doc.get('id'):
            continue

        post_id = doc.get('id')
        title = (doc.get('title') or '').strip()
        content = (doc.get('content') or '').strip()

        cleaned_content = _preprocess_content(content)
        chunks = _split_with_langchain(cleaned_content)
        
        if title and chunks:
            chunks[0] = f"{title}. {chunks[0]}"
        elif title and not chunks:
            chunks = [title]

        for i, chunk_text in enumerate(chunks):
            if len(chunk_text.strip()) < config.MIN_CHUNK_SIZE:
                continue
            
            vector = get_embedding(chunk_text)
            if vector is None:
                logger.warning(f"Embedding oluşturulamayan chunk atlandı: post_id {post_id}, chunk_no {i}")
                continue
            
            chunk_doc = {
                'id': f"{post_id}_{i}",
                'original_post_id': str(post_id),
                'title': title,
                'content': chunk_text,
                '_vectors': { 'default': vector }
            }
            documents_to_index.append(chunk_doc)

    logger.info(f"✓ {len(documents_to_index)} doküman (chunk) hazırlandı")

    if not documents_to_index:
        logger.warning("Meilisearch'e eklenecek hiç doküman bulunamadı. Script sonlandırılıyor.")
        return

    logger.info(f"Dökümanlar '{config.INDEX_NAME}' index'ine ekleniyor...")
    t = index.add_documents(documents_to_index, primary_key='id')
    _wait_task(client, t)
    logger.info("✓ Dökümanlar başarıyla eklendi.")

if __name__ == '__main__':
    run()