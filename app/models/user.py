"""
User model ve database işlemleri
"""
import logging
from datetime import datetime
from core.database import execute_query
from services.auth import auth_service

logger = logging.getLogger(__name__)

class UserModel:
    def __init__(self):
        self.table_name = 'users'
    
    def create_user_table(self):
        try:
            create_table_query = f"""
            CREATE TABLE IF NOT EXISTS {self.table_name} (
                id INT AUTO_INCREMENT PRIMARY KEY,
                username VARCHAR(255) NOT NULL UNIQUE,
                password VARCHAR(255) NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci
            """
            
            execute_query(create_table_query)
            logger.info(f"{self.table_name} tablosu kontrol edildi/oluşturuldu")
            return True
        except Exception as e:
            logger.error(f"Tablo oluşturma hatası: {e}")
            return False
    
    def register_user(self, username: str, password: str) -> dict:
        try:
            if not username or len(username.strip()) < 3:
                return {'success': False, 'error': 'Kullanıcı adı en az 3 karakter olmalı'}
            
            if not password or len(password) < 6:
                return {'success': False, 'error': 'Şifre en az 6 karakter olmalı'}
            
            username = username.strip().lower()
            
            existing_user = self.get_user_by_username(username)
            if existing_user:
                return {'success': False, 'error': 'Bu kullanıcı adı zaten kullanılıyor'}
            
            hashed_password = auth_service.hash_password(password)
            
            insert_query = f"""
            INSERT INTO {self.table_name} (username, password, created_at)
            VALUES (%s, %s, %s)
            """
            
            result = execute_query(insert_query, (username, hashed_password, datetime.now()))
            
            if result > 0:
                new_user = self.get_user_by_username(username)
                if new_user:
                    token = auth_service.generate_token(new_user['id'], new_user['username'])
                    
                    return {
                        'success': True,
                        'message': 'Kullanıcı başarıyla oluşturuldu',
                        'user': {
                            'id': new_user['id'],
                            'username': new_user['username'],
                            'created_at': new_user['created_at']
                        },
                        'token': token
                    }
            
            return {'success': False, 'error': 'Kullanıcı oluşturulamadı'}
            
        except Exception as e:
            logger.error(f"Kullanıcı kayıt hatası: {e}")
            return {'success': False, 'error': f'Kayıt sırasında hata oluştu: {str(e)}'}
    
    def login_user(self, username: str, password: str) -> dict:
        try:
            if not username or not password:
                return {'success': False, 'error': 'Kullanıcı adı ve şifre gerekli'}
            
            username = username.strip().lower()
            
            user = self.get_user_by_username(username)
            if not user:
                return {'success': False, 'error': 'Kullanıcı bulunamadı'}
            
            if not auth_service.verify_password(password, user['password']):
                return {'success': False, 'error': 'Yanlış şifre'}
            
            token = auth_service.generate_token(user['id'], user['username'])
            
            return {
                'success': True,
                'message': 'Giriş başarılı',
                'user': {
                    'id': user['id'],
                    'username': user['username'],
                    'created_at': user['created_at']
                },
                'token': token
            }
            
        except Exception as e:
            logger.error(f"Kullanıcı giriş hatası: {e}")
            return {'success': False, 'error': f'Giriş sırasında hata oluştu: {str(e)}'}
    
    def get_user_by_username(self, username: str) -> dict:
        try:
            query = f"SELECT id, username, password, created_at FROM {self.table_name} WHERE username = %s"
            result = execute_query(query, (username,))
            
            if result and len(result) > 0:
                user_data = result[0]
                return {
                    'id': user_data[0],
                    'username': user_data[1],
                    'password': user_data[2],
                    'created_at': user_data[3]
                }
            
            return None
            
        except Exception as e:
            logger.error(f"Kullanıcı getirme hatası: {e}")
            return None
    
    def get_user_by_id(self, user_id: int) -> dict:
        try:
            query = f"SELECT id, username, created_at FROM {self.table_name} WHERE id = %s"
            result = execute_query(query, (user_id,))
            
            if result and len(result) > 0:
                user_data = result[0]
                return {
                    'id': user_data[0],
                    'username': user_data[1],
                    'created_at': user_data[2]
                }
            
            return None
            
        except Exception as e:
            logger.error(f"Kullanıcı getirme hatası: {e}")
            return None
    
    def get_all_users(self) -> list:
        try:
            query = f"SELECT id, username, created_at FROM {self.table_name} ORDER BY created_at DESC"
            result = execute_query(query)
            
            users = []
            if result:
                for user_data in result:
                    users.append({
                        'id': user_data[0],
                        'username': user_data[1],
                        'created_at': user_data[2]
                    })
            
            return users
            
        except Exception as e:
            logger.error(f"Kullanıcı listesi getirme hatası: {e}")
            return []
    
    def delete_user(self, user_id: int) -> bool:
        try:
            query = f"DELETE FROM {self.table_name} WHERE id = %s"
            result = execute_query(query, (user_id,))
            return result > 0
            
        except Exception as e:
            logger.error(f"Kullanıcı silme hatası: {e}")
            return False

user_model = UserModel()
