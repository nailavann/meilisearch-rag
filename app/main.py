#!/usr/bin/env python3
"""
Kadın Sağlığı Chatbot - Ana başlatma dosyası
"""
import logging
from core.config import config

# Logging setup
logging.basicConfig(
    level=logging.WARNING,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


# Configuration kontrolü
missing_vars = config.validate()

if missing_vars:
    logger.warning(f"⚠️  UYARI: Eksik environment değişkenleri: {', '.join(missing_vars)}")
else:
    logger.info("✅ Tüm environment değişkenleri mevcut")


# Flask uygulamasını başlat
from web.app import app
app.run(host=config.FLASK_HOST, port=config.FLASK_PORT)
