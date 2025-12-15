import logging
import time
from flask import Flask, render_template, request, jsonify
from flask_cors import CORS
from services.search import SearchService
from core.common import openrouter_client
from core.config import config
from services.auth import token_required
from models.user import user_model
from models.chat import chat_model

logging.basicConfig(
    level=logging.WARNING,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

app = Flask(__name__)
CORS(app)
search_service = SearchService()

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/search', methods=['POST'])
@token_required
def search():
    try:
        data = request.get_json()
        query = data.get('query', '').strip()
        conversation_id = data.get('conversation_id')
        
        if not query:
            return jsonify({'error': 'Soru boş olamaz'}), 400
        
        user_id = request.current_user['user_id']
        if conversation_id:
            try:
                conversation_id = int(conversation_id)
                user_conversations = chat_model.get_user_conversations(user_id)
                conv_ids = [c['id'] for c in user_conversations]
                if conversation_id not in conv_ids:
                    conversation_id = None
            except (ValueError, TypeError):
                conversation_id = None
        chat_context = chat_model.get_chat_context_for_llm(user_id, conversation_id)
        result = search_service.search_documents(query,  chat_context=chat_context)
        
        answer = result.get('answer', '')
        if not conversation_id:
            conversation_id = chat_model.create_conversation(user_id, f"Soru: {query[:50]}...")
        
        if conversation_id:
            chat_model.add_message(conversation_id, 'user', query)
            chat_model.add_message(conversation_id, 'assistant', answer)
            result['conversation_id'] = conversation_id
        
        return jsonify(result)
        
    except ValueError as e:
        logger.warning(f"Geçersiz sorgu: {e}")
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        logger.error(f"Arama hatası: {e}")
        return jsonify({'error': f'Bir hata oluştu: {str(e)}'}), 500

@app.route('/health', methods=['GET'])
def health_check():
    health_status = {
        'status': 'healthy',
        'timestamp': time.time(),
        'services': {}
    }
    
    meili_health = search_service.health_check()
    health_status['services']['meilisearch'] = meili_health
    
    try:
        response = openrouter_client.chat.completions.create(
            model=config.LLM_MODEL,
            messages=[{"role": "user", "content": "test"}],
            max_tokens=5
        )
        health_status['services']['openrouter_llm'] = {
            'status': 'healthy',
            'available': True,
            'model': config.LLM_MODEL
        }
    except Exception as e:
        logger.error(f"OpenRouter health check hatası: {e}")
        health_status['services']['openrouter_llm'] = {
            'status': 'error',
            'available': False,
            'error': str(e)
        }
    
    services = health_status['services']
    if all(service['available'] for service in services.values()):
        health_status['status'] = 'healthy'
    elif any(service['available'] for service in services.values()):
        health_status['status'] = 'degraded'
    else:
        health_status['status'] = 'unhealthy'
    
    status_code = 200 if health_status['status'] == 'healthy' else 503
    return jsonify(health_status), status_code

@app.route('/meili/health', methods=['GET'])
def meili_health():
    try:
        health = search_service.health_check()
        return jsonify({
            'meilisearch': health,
            'timestamp': time.time()
        })
    except Exception as e:
        logger.error(f"Meilisearch health endpoint hatası: {e}")
        return jsonify({
            'error': f'Meilisearch bağlantı hatası: {str(e)}',
            'timestamp': time.time()
        }), 503

@app.route('/meili/stats', methods=['GET'])
def meili_stats():
    try:
        stats = search_service.get_stats()
        stats['timestamp'] = time.time()
        return jsonify(stats)
    except Exception as e:
        logger.error(f"Stats endpoint hatası: {e}")
        return jsonify({
            'error': f'Meilisearch stats hatası: {str(e)}',
            'timestamp': time.time()
        }), 500

@app.route('/mysql/health', methods=['GET'])
def mysql_health():
    try:
        from core.database import test_mysql_connection, get_database_info
        
        success, result = test_mysql_connection()
        if success:
            db_info = get_database_info()
            return jsonify({
                'status': 'healthy',
                'mysql_version': result,
                'database_info': db_info,
                'timestamp': time.time()
            }), 200
        else:
            return jsonify({
                'status': 'error',
                'error': result,
                'timestamp': time.time()
            }), 503
            
    except Exception as e:
        logger.error(f"MySQL health check hatası: {e}")
        return jsonify({
            'status': 'error',
            'error': str(e),
            'timestamp': time.time()
        }), 503

@app.route('/auth/register', methods=['POST'])
def register():
    try:
        data = request.get_json()
        username = data.get('username', '').strip()
        password = data.get('password', '')
        
        if not username or not password:
            return jsonify({'error': 'Kullanıcı adı ve şifre gerekli'}), 400
        
        result = user_model.register_user(username, password)
        
        if result['success']:
            return jsonify({
                'message': result['message'],
                'user': result['user'],
                'token': result['token']
            }), 201
        else:
            return jsonify({'error': result['error']}), 400
            
    except Exception as e:
        logger.error(f"Register endpoint hatası: {e}")
        return jsonify({'error': 'Kayıt sırasında hata oluştu'}), 500

@app.route('/auth/login', methods=['POST'])
def login():
    try:
        data = request.get_json()
        username = data.get('username', '').strip()
        password = data.get('password', '')
        
        if not username or not password:
            return jsonify({'error': 'Kullanıcı adı ve şifre gerekli'}), 400
        
        result = user_model.login_user(username, password)
        
        if result['success']:
            return jsonify({
                'message': result['message'],
                'user': result['user'],
                'token': result['token']
            }), 200
        else:
            return jsonify({'error': result['error']}), 401
            
    except Exception as e:
        logger.error(f"Login endpoint hatası: {e}")
        return jsonify({'error': 'Giriş sırasında hata oluştu'}), 500

@app.route('/auth/me', methods=['GET'])
@token_required
def get_current_user():
    try:
        user_id = request.current_user['user_id']
        user = user_model.get_user_by_id(user_id)
        
        if user:
            return jsonify({'user': user}), 200
        else:
            return jsonify({'error': 'Kullanıcı bulunamadı'}), 404
            
    except Exception as e:
        logger.error(f"Get current user hatası: {e}")
        return jsonify({'error': 'Kullanıcı bilgileri alınamadı'}), 500

@app.route('/auth/users', methods=['GET'])
@token_required
def get_all_users():
    try:
        users = user_model.get_all_users()
        return jsonify({'users': users}), 200
        
    except Exception as e:
        logger.error(f"Get all users hatası: {e}")
        return jsonify({'error': 'Kullanıcı listesi alınamadı'}), 500

@app.route('/auth', methods=['GET'])
def auth_page():
    return render_template('auth.html')


@app.route('/conversations', methods=['GET'])
@token_required
def get_user_conversations():
    try:
        user_id = request.current_user['user_id']
        conversations = chat_model.get_user_conversations(user_id)
        return jsonify({'conversations': conversations}), 200
        
    except Exception as e:
        logger.error(f"Conversations getirme hatası: {e}")
        return jsonify({'error': 'Conversations alınamadı'}), 500

@app.route('/conversation/<int:conversation_id>/messages', methods=['GET'])
@token_required
def get_conversation_messages(conversation_id):
    try:
        user_id = request.current_user['user_id']
        # Conversation'ın user'a ait olduğunu kontrol et
        conversations = chat_model.get_user_conversations(user_id)
        conv_ids = [c['id'] for c in conversations]
        
        if conversation_id not in conv_ids:
            return jsonify({'error': 'Conversation bulunamadı'}), 404
            
        messages = chat_model.get_conversation_messages(conversation_id)
        return jsonify({'messages': messages}), 200
        
    except Exception as e:
        logger.error(f"Conversation mesajları getirme hatası: {e}")
        return jsonify({'error': 'Mesajlar alınamadı'}), 500

@app.route('/system/info', methods=['GET'])
def system_info():
    return jsonify({
        'app_name': 'Kadın Sağlığı Chatbot',
        'version': '1.0.0',
        'index_name': config.INDEX_NAME,
        'score_threshold': config.SCORE_THRESHOLD,
        'environment': {
            'meili_host': config.MEILI_HOST,

            'has_openrouter_key': bool(config.OPENROUTER_API_KEY),
        },
        'timestamp': time.time()
    })


if __name__ == '__main__':
    app.run(host=config.FLASK_HOST, port=config.FLASK_PORT)

