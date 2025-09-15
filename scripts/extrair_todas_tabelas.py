import pandas as pd
import pymysql
from config_mysql import MYSQL_CONFIG
from datetime import datetime
import os

print("🚀 Iniciando extração de todas as tabelas...")
timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

# Configuração das tabelas para extrair
TABELAS_CONFIG = {
    'historico_saldo': {
        'query': '''
            SELECT 
                empresa_id,
                produto_id,
                saldo_empresa,
                saldo_cd,
                vencimento,
                valor_medio_unitario,
                estoque_id,
                data
            FROM relatorios.historico_saldo_consolidado_por_empresa_estoque
            ORDER BY data DESC
        ''',
        'arquivo': f'historico_saldo_{timestamp}.parquet'
    },
    'produtos': {
        'query': '''
            SELECT 
                produto_id,
                descricao
            FROM ilogix.produto
        ''',
        'arquivo': f'produtos_{timestamp}.parquet'
    },
    'produto_codigo': {
        'query': '''
            SELECT 
                produto_id,
                codigo
            FROM ilogix.produto_codigo
        ''',
        'arquivo': f'produto_codigo_{timestamp}.parquet'
    },
    'estoques': {
        'query': '''
            SELECT 
                estoque_id,
                nome
            FROM ilogix.estoque
        ''',
        'arquivo': f'estoques_{timestamp}.parquet'
    }
}

def extrair_tabela(nome_tabela, config):
    """Extrai uma tabela específica"""
    print(f"\n📥 Extraindo {nome_tabela}...")
    
    try:
        # Conecta no MySQL
        conexao = pymysql.connect(**MYSQL_CONFIG)
        
        # Executa query e carrega dados
        print(f"⏳ Executando query de {nome_tabela}...")
        df = pd.read_sql(config['query'], conexao)
        conexao.close()
        
        # Salva arquivo
        arquivo = config['arquivo']
        df.to_parquet(arquivo, index=False)
        
        # Calcula tamanho
        tamanho_mb = os.path.getsize(arquivo) / 1024 / 1024
        
        print(f"✅ {nome_tabela}: {len(df):,} registros salvos")
        print(f"📁 Arquivo: {arquivo} ({tamanho_mb:.2f} MB)")
        
        return True, len(df)
        
    except Exception as e:
        print(f"❌ Erro ao extrair {nome_tabela}: {e}")
        return False, 0

# Executa extração de todas as tabelas
print("=" * 60)
total_registros = 0
tabelas_ok = 0

for nome, config in TABELAS_CONFIG.items():
    sucesso, registros = extrair_tabela(nome, config)
    if sucesso:
        tabelas_ok += 1
        total_registros += registros
    print("-" * 40)

# Resumo final
print("\n🏁 RESUMO FINAL:")
print("=" * 40)
print(f"✅ Tabelas extraídas: {tabelas_ok}/{len(TABELAS_CONFIG)}")
print(f"📊 Total de registros: {total_registros:,}")
print(f"🕐 Timestamp: {timestamp}")

if tabelas_ok == len(TABELAS_CONFIG):
    print("\n🎉 SUCESSO! Todas as tabelas foram extraídas!")
    print("\n📋 Próximos passos:")
    print("1. Execute o script de JOIN para combinar os dados")
    print("2. Os arquivos estão prontos para análise")
else:
    print(f"\n⚠️  Algumas tabelas falharam. Verifique os erros acima.")

print(f"\n📁 Arquivos gerados:")
for nome, config in TABELAS_CONFIG.items():
    print(f"   - {config['arquivo']}")