"""
MySQL bağlantı ve temel işlemler için utility fonksiyonları
"""
import logging
import pymysql
from core.config import config

logger = logging.getLogger(__name__)


def test_mysql_connection():
    try:
        connection = pymysql.connect(
            host=config.MYSQL_HOST,
            port=config.MYSQL_PORT,
            user=config.MYSQL_USER,
            password=config.MYSQL_PASSWORD,
            database=config.MYSQL_DATABASE,
            charset='utf8mb4'
        )
        
        with connection.cursor() as cursor:
            cursor.execute("SELECT VERSION()")
            version = cursor.fetchone()[0]
            pass
            
        connection.close()
        return True, version
        
    except Exception as e:
        logger.error(f"MySQL bağlantı hatası: {e}")
        return False, str(e)


def get_mysql_connection():
    try:
        connection = pymysql.connect(
            host=config.MYSQL_HOST,
            port=config.MYSQL_PORT,
            user=config.MYSQL_USER,
            password=config.MYSQL_PASSWORD,
            database=config.MYSQL_DATABASE,
            charset='utf8mb4',
            autocommit=True
        )
        return connection
    except Exception as e:
        logger.error(f"MySQL bağlantı oluşturma hatası: {e}")
        raise


def execute_query(query, params=None):
    connection = None
    try:
        connection = get_mysql_connection()
        with connection.cursor() as cursor:
            cursor.execute(query, params)
            if query.strip().upper().startswith('SELECT'):
                return cursor.fetchall()
            else:
                return cursor.rowcount
    except Exception as e:
        logger.error(f"Query execution hatası: {e}")
        raise
    finally:
        if connection:
            connection.close()


def get_database_info():
    try:
        info = {}
        
        version_query = "SELECT VERSION()"
        result = execute_query(version_query)
        info['mysql_version'] = result[0][0] if result else 'Unknown'
        
        db_query = "SELECT DATABASE()"
        result = execute_query(db_query)
        info['database_name'] = result[0][0] if result else 'Unknown'
        
        tables_query = """
        SELECT COUNT(*) 
        FROM information_schema.tables 
        WHERE table_schema = DATABASE()
        """
        result = execute_query(tables_query)
        info['table_count'] = result[0][0] if result else 0
        
        info['connection_info'] = {
            'host': config.MYSQL_HOST,
            'port': config.MYSQL_PORT,
            'database': config.MYSQL_DATABASE,
            'user': config.MYSQL_USER
        }
        
        return info
        
    except Exception as e:
        logger.error(f"Database info alma hatası: {e}")
        return {'error': str(e)}


if __name__ == '__main__':
    logging.basicConfig(level=logging.INFO)
    
    print("MySQL Bağlantı Testi")
    print("=" * 40)
    
    success, result = test_mysql_connection()
    if success:
        print(f"✅ Bağlantı başarılı: {result}")
        
        print("\nDatabase Bilgileri:")
        info = get_database_info()
        for key, value in info.items():
            print(f"  {key}: {value}")
    else:
        print(f"❌ Bağlantı başarısız: {result}")
