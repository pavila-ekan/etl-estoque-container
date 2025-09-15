#!/usr/bin/env python3
"""
Pipeline ETL para análise de estoque farmacêutico
Ponto de entrada principal do container Docker
"""

import os
import sys
import logging
from datetime import datetime

# Configurar logging
def setup_logging():
    """Configura o sistema de logs"""
    log_dir = '/app/logs'
    os.makedirs(log_dir, exist_ok=True)
    
    log_file = os.path.join(log_dir, f'etl_{datetime.now().strftime("%Y%m%d_%H%M%S")}.log')
    
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(log_file),
            logging.StreamHandler(sys.stdout)
        ]
    )
    return logging.getLogger(__name__)

def main():
    """Função principal do pipeline ETL"""
    logger = setup_logging()
    logger.info("Iniciando pipeline ETL de estoque...")
    
    try:
        # Verificar variáveis de ambiente
        required_vars = ['MYSQL_HOST', 'MYSQL_USER', 'MYSQL_PASSWORD', 'MYSQL_DATABASE']
        missing_vars = [var for var in required_vars if not os.getenv(var)]
        
        if missing_vars:
            logger.error(f"Variáveis de ambiente obrigatórias não definidas: {missing_vars}")
            sys.exit(1)
        
        logger.info("Variáveis de ambiente verificadas com sucesso")
        
        # Importar e executar scripts
        logger.info("Importando módulos...")
        
        # 1. Extrair tabelas
        logger.info("Executando extração de todas as tabelas...")
        from extrair_todas_tabelas import main as extrair_tabelas
        extrair_tabelas()
        
        # 2. Extrair histórico em chunks
        logger.info("Executando extração do histórico em chunks...")
        from extrair_historico_chunks import main as extrair_historico
        extrair_historico()
        
        # 3. Fazer JOIN e processar dados
        logger.info("Executando JOIN e processamento final...")
        from join_dados_quicksight import main as processar_dados
        processar_dados()
        
        logger.info("Pipeline ETL concluído com sucesso!")
        
    except Exception as e:
        logger.error(f"Erro durante execução do pipeline: {str(e)}")
        sys.exit(1)

if __name__ == "__main__":
    main()