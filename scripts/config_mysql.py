import os
from dotenv import load_dotenv

# Carregar variáveis de ambiente do arquivo .env (se existir)
load_dotenv()

def get_mysql_config():
    """
    Retorna configuração do MySQL usando variáveis de ambiente
    """
    config = {
        'host': os.getenv('MYSQL_HOST'),
        'user': os.getenv('MYSQL_USER'), 
        'password': os.getenv('MYSQL_PASSWORD'),
        'database': os.getenv('MYSQL_DATABASE'),
        'port': int(os.getenv('MYSQL_PORT', 3306)),
        'charset': 'utf8mb4'
    }
    
    # Verificar se todas as variáveis obrigatórias estão definidas
    required_vars = ['host', 'user', 'password', 'database']
    missing_vars = [var for var in required_vars if not config[var]]
    
    if missing_vars:
        raise ValueError(f"Variáveis de ambiente MySQL não definidas: {missing_vars}")
    
    return config

def get_connection_string():
    """
    Retorna string de conexão para pandas/SQLAlchemy
    """
    config = get_mysql_config()
    connection_string = f"mysql+pymysql://{config['user']}:{config['password']}@{config['host']}:{config['port']}/{config['database']}?charset={config['charset']}"
    return connection_string

def get_engine():
    """
    Retorna engine SQLAlchemy para pandas
    """
    try:
        from sqlalchemy import create_engine
        engine = create_engine(get_connection_string())
        return engine
    except ImportError:
        raise ImportError("SQLAlchemy não está instalado. Execute: pip install sqlalchemy")

# Aliases para compatibilidade com código existente
def get_connection_params():
    """Alias para get_mysql_config() - mantém compatibilidade"""
    return get_mysql_config()

# Configuração padrão (para referência)
try:
    MYSQL_CONFIG = get_mysql_config()
    CONNECTION_STRING = get_connection_string()
except Exception as e:
    print(f"Aviso: Não foi possível carregar configuração MySQL: {e}")
    MYSQL_CONFIG = None
    CONNECTION_STRING = None