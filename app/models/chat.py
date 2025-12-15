"""
Chat model - Conversations ve Messages yönetimi
"""
import logging
from datetime import datetime
from typing import List, Dict, Optional
from core.database import execute_query, get_mysql_connection
from core.config import config

logger = logging.getLogger(__name__)

class ChatModel:
    def __init__(self):
        self.window_size = config.CHAT_WINDOW_SIZE

    def create_conversation(self, user_id: int, title: str = None) -> Optional[int]:
        """Yeni conversation oluştur"""
        connection = None
        try:
            connection = get_mysql_connection()
            with connection.cursor() as cursor:
                now = datetime.now()
                cursor.execute("""
                    INSERT INTO conversations (user_id, title, created_at, updated_at)
                    VALUES (%s, %s, %s, %s)
                """, (user_id, title or "Yeni Sohbet", now, now))
                
                cursor.execute("SELECT LAST_INSERT_ID()")
                result = cursor.fetchone()
                return result[0] if result else None
        except Exception as e:
            logger.error(f"Conversation oluşturma hatası: {e}")
            return None
        finally:
            if connection:
                connection.close()
    
    def add_message(self, conversation_id: int, role: str, content: str) -> Optional[int]:
        """Conversation'a mesaj ekle ve updated_at güncelle"""
        connection = None
        try:
            connection = get_mysql_connection()
            with connection.cursor() as cursor:
                now = datetime.now()
                cursor.execute("""
                    INSERT INTO messages (conversation_id, role, content, created_at)
                    VALUES (%s, %s, %s, %s)
                """, (conversation_id, role, content, now))
                
                cursor.execute("""
                    UPDATE conversations SET updated_at = %s WHERE id = %s
                """, (now, conversation_id))
                
                cursor.execute("SELECT LAST_INSERT_ID()")
                result = cursor.fetchone()
                return result[0] if result else None
        except Exception as e:
            logger.error(f"Mesaj ekleme hatası: {e}")
            return None
        finally:
            if connection:
                connection.close()
    
    def get_conversation_messages(self, conversation_id: int) -> List[Dict]:
        """Conversation'ın tüm mesajlarını al"""
        try:
            result = execute_query("""
                SELECT id, role, content, created_at
                FROM messages
                WHERE conversation_id = %s
                ORDER BY created_at ASC
            """, (conversation_id,))
            
            return [{
                'id': row[0],
                'role': row[1],
                'content': row[2],
                'created_at': row[3]
            } for row in result] if result else []
        except Exception as e:
            logger.error(f"Conversation mesajları getirme hatası: {e}")
            return []
    
    def get_user_conversations(self, user_id: int) -> List[Dict]:
        """User'ın tüm conversation'larını al (en son güncellenen önce)"""
        try:
            result = execute_query("""
                SELECT id, title, created_at, updated_at
                FROM conversations
                WHERE user_id = %s
                ORDER BY updated_at DESC
            """, (user_id,))
            
            return [{
                'id': row[0],
                'title': row[1],
                'created_at': row[2],
                'updated_at': row[3]
            } for row in result] if result else []
        except Exception as e:
            logger.error(f"User conversation'ları getirme hatası: {e}")
            return []
    
    def get_chat_context_for_llm(self, user_id: int, conversation_id: int = None, limit: int = None) -> str:
        """LLM için context oluştur (conversation bazlı veya genel)"""
        try:
            if limit is None:
                limit = self.window_size
            
            if conversation_id:
                # Mevcut conversation'dan context al
                result = execute_query("""
                    SELECT role, content
                    FROM messages
                    WHERE conversation_id = %s
                    ORDER BY created_at DESC
                    LIMIT %s
                """, (conversation_id, limit))
            else:
                # Yeni conversation için genel user context'i al
                result = execute_query("""
                    SELECT m.role, m.content
                    FROM messages m
                    JOIN conversations c ON m.conversation_id = c.id
                    WHERE c.user_id = %s
                    ORDER BY m.created_at DESC
                    LIMIT %s
                """, (user_id, limit))
            
            if not result:
                return ""
            
            context_parts = [
                f"{'Kullanıcı' if row[0] == 'user' else 'Asistan'}: {row[1]}"
                for row in reversed(result)
            ]
            
            return f"Önceki konuşma:\n{chr(10).join(context_parts)}\n\n" if context_parts else ""
        except Exception as e:
            logger.error(f"LLM context hazırlama hatası: {e}")
            return ""
    
    def get_user_stats(self, user_id: int) -> Dict:
        """User'ın mesaj istatistiklerini al"""
        try:
            result = execute_query("""
                SELECT
                    COUNT(*) as total_messages,
                    COUNT(DISTINCT DATE(m.created_at)) as active_days,
                    MIN(m.created_at) as first_message,
                    MAX(m.created_at) as last_message
                FROM messages m
                JOIN conversations c ON m.conversation_id = c.id
                WHERE c.user_id = %s
            """, (user_id,))
            
            if result and result[0]:
                return {
                    'total_messages': result[0][0],
                    'active_days': result[0][1],
                    'first_message': result[0][2],
                    'last_message': result[0][3]
                }
            
            return {
                'total_messages': 0,
                'active_days': 0,
                'first_message': None,
                'last_message': None
            }
        except Exception as e:
            logger.error(f"Kullanıcı istatistikleri hatası: {e}")
            return {
                'total_messages': 0,
                'active_days': 0,
                'first_message': None,
                'last_message': None
            }

chat_model = ChatModel()
