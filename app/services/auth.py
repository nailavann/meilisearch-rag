"""
Authentication service - JWT token yönetimi ve şifre hashleme
"""
import jwt
import bcrypt
import logging
from datetime import datetime, timedelta
from functools import wraps
from flask import request, jsonify, current_app
from core.config import config

logger = logging.getLogger(__name__)

class AuthService:
    def __init__(self):
        self.secret_key = getattr(config, 'JWT_SECRET_KEY')
        self.algorithm = 'HS256'
        self.token_expiry_hours = 24
    
    def hash_password(self, password: str) -> str:
        try:
            password_bytes = password.encode('utf-8')
            salt = bcrypt.gensalt()
            hashed = bcrypt.hashpw(password_bytes, salt)
            return hashed.decode('utf-8')
        except Exception as e:
            logger.error(f"Şifre hashleme hatası: {e}")
            raise
    
    def verify_password(self, password: str, hashed_password: str) -> bool:
        try:
            password_bytes = password.encode('utf-8')
            hashed_bytes = hashed_password.encode('utf-8')
            return bcrypt.checkpw(password_bytes, hashed_bytes)
        except Exception as e:
            logger.error(f"Şifre doğrulama hatası: {e}")
            return False
    
    def generate_token(self, user_id: int, username: str) -> str:
        try:
            payload = {
                'user_id': user_id,
                'username': username,
                'exp': datetime.utcnow() + timedelta(hours=self.token_expiry_hours),
                'iat': datetime.utcnow()
            }
            
            token = jwt.encode(payload, self.secret_key, algorithm=self.algorithm)
            return token
        except Exception as e:
            logger.error(f"Token oluşturma hatası: {e}")
            raise
    
    def verify_token(self, token: str) -> dict:
        try:
            payload = jwt.decode(token, self.secret_key, algorithms=[self.algorithm])
            return payload
        except jwt.ExpiredSignatureError:
            logger.warning("Token süresi dolmuş")
            return None
        except jwt.InvalidTokenError as e:
            logger.warning(f"Geçersiz token: {e}")
            return None
        except Exception as e:
            logger.error(f"Token doğrulama hatası: {e}")
            return None
    
    def extract_token_from_header(self, auth_header: str) -> str:
        if not auth_header:
            return None
        
        parts = auth_header.split()
        if len(parts) != 2 or parts[0].lower() != 'bearer':
            return None
        
        return parts[1]

auth_service = AuthService()

def token_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        token = None
        auth_header = request.headers.get('Authorization')
        
        if auth_header:
            token = auth_service.extract_token_from_header(auth_header)
        
        if not token:
            return jsonify({'error': 'Token gerekli'}), 401
        
        payload = auth_service.verify_token(token)
        if not payload:
            return jsonify({'error': 'Geçersiz veya süresi dolmuş token'}), 401
        
        request.current_user = {
            'user_id': payload['user_id'],
            'username': payload['username']
        }
        
        return f(*args, **kwargs)
    
    return decorated

def optional_token(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        token = None
        auth_header = request.headers.get('Authorization')
        
        if auth_header:
            token = auth_service.extract_token_from_header(auth_header)
        
        if token:
            payload = auth_service.verify_token(token)
            if payload:
                request.current_user = {
                    'user_id': payload['user_id'],
                    'username': payload['username']
                }
            else:
                request.current_user = None
        else:
            request.current_user = None
        
        return f(*args, **kwargs)
    
    return decorated
