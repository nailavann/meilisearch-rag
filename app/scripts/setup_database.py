#!/usr/bin/env python3
"""
Database setup script - Conversations ve Messages tabloları
"""
import os
import sys
import logging
import pymysql
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(level=logging.WARNING, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Database bağlantı bilgileri
DB_CONFIG = {
    'host': os.getenv('MYSQL_HOST', 'localhost'),
    'port': int(os.getenv('MYSQL_PORT', '3306')),
    'user': os.getenv('MYSQL_USER', 'root'),
    'password': os.getenv('MYSQL_PASSWORD', ''),
    'database': os.getenv('MYSQL_DATABASE', 'app_chatbot'),
    'charset': 'utf8mb4'
}

def create_database_if_not_exists():
    """Veritabanını oluştur"""
    try:
        connection = pymysql.connect(
            host=DB_CONFIG['host'],
            port=DB_CONFIG['port'],
            user=DB_CONFIG['user'],
            password=DB_CONFIG['password'],
            charset=DB_CONFIG['charset']
        )
        
        with connection.cursor() as cursor:
            cursor.execute(f"CREATE DATABASE IF NOT EXISTS `{DB_CONFIG['database']}` CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci")
            logger.info(f"✅ Database '{DB_CONFIG['database']}' hazır")
        
        connection.close()
        return True
    except Exception as e:
        logger.error(f"❌ Database oluşturma hatası: {e}")
        return False

def get_connection():
    """Database bağlantısı al"""
    try:
        return pymysql.connect(**DB_CONFIG)
    except Exception as e:
        logger.error(f"❌ Bağlantı hatası: {e}")
        return None

def create_users_table():
    """Users tablosunu oluştur"""
    try:
        connection = get_connection()
        if not connection:
            return False
            
        with connection.cursor() as cursor:
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS `users` (
                    `id` INT AUTO_INCREMENT PRIMARY KEY,
                    `username` VARCHAR(255) NOT NULL UNIQUE,
                    `password` VARCHAR(255) NOT NULL,
                    `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci
            """)
            logger.info("✅ Users tablosu hazır")
        
        connection.close()
        return True
    except Exception as e:
        logger.error(f"❌ Users tablosu hatası: {e}")
        return False


def create_conversations_table():
    """Conversations tablosunu oluştur"""
    try:
        connection = get_connection()
        if not connection:
            return False
            
        with connection.cursor() as cursor:
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS `conversations` (
                    `id` INT AUTO_INCREMENT PRIMARY KEY,
                    `user_id` INT NOT NULL,
                    `title` VARCHAR(255) NULL,
                    `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    `updated_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                    INDEX `idx_user_id` (`user_id`),
                    INDEX `idx_user_created` (`user_id`, `created_at`),
                    FOREIGN KEY (`user_id`) REFERENCES `users`(`id`) ON DELETE CASCADE
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci
            """)
            logger.info("✅ Conversations tablosu hazır")
        
        connection.close()
        return True
    except Exception as e:
        logger.error(f"❌ Conversations tablosu hatası: {e}")
        return False

def create_messages_table():
    """Messages tablosunu oluştur"""
    try:
        connection = get_connection()
        if not connection:
            return False
            
        with connection.cursor() as cursor:
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS `messages` (
                    `id` INT AUTO_INCREMENT PRIMARY KEY,
                    `conversation_id` INT NOT NULL,
                    `role` ENUM('user', 'assistant') NOT NULL,
                    `content` TEXT NOT NULL,
                    `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    INDEX `idx_conversation_id` (`conversation_id`),
                    INDEX `idx_conversation_created` (`conversation_id`, `created_at`),
                    FOREIGN KEY (`conversation_id`) REFERENCES `conversations`(`id`) ON DELETE CASCADE
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci
            """)
            logger.info("✅ Messages tablosu hazır")
        
        connection.close()
        return True
    except Exception as e:
        logger.error(f"❌ Messages tablosu hatası: {e}")
        return False


def check_tables():
    try:
        connection = get_connection()
        if not connection:
            return False
            
        with connection.cursor() as cursor:
            # Users tablosu
            cursor.execute("SELECT COUNT(*) FROM users")
            user_count = cursor.fetchone()[0]
            
            # Conversations tablosu
            cursor.execute("SELECT COUNT(*) FROM conversations")
            conversation_count = cursor.fetchone()[0]
            
            # Messages tablosu
            cursor.execute("SELECT COUNT(*) FROM messages")
            message_count = cursor.fetchone()[0]
            
            logger.info(f"📊 Tablo durumu:")
            logger.info(f"   👥 Users: {user_count} kayıt")
            logger.info(f"   🗣️ Conversations: {conversation_count} kayıt")
            logger.info(f"   📝 Messages: {message_count} kayıt")
        
        connection.close()
        return True
        
    except Exception as e:
        logger.error(f"❌ Tablo kontrol hatası: {e}")
        return False

def main():
    """Ana kurulum fonksiyonu"""
    logger.info("🚀 Database setup başlatılıyor...")
    logger.info(f"📍 {DB_CONFIG['host']}:{DB_CONFIG['port']}/{DB_CONFIG['database']}")
    
    steps = [
        (create_database_if_not_exists, "Database"),
        (create_users_table, "Users tablosu"),
        (create_conversations_table, "Conversations tablosu"),
        (create_messages_table, "Messages tablosu")
    ]
    
    for func, name in steps:
        if not func():
            logger.error(f"❌ {name} oluşturulamadı")
            sys.exit(1)
    
    check_tables()
    logger.info("🎉 Kurulum tamamlandı!")

if __name__ == "__main__":
    main()
