import pandas as pd
import duckdb
from datetime import datetime
import os
import glob

print("🚀 Preparando dados para QuickSight...")
print("=" * 60)

def encontrar_arquivo_mais_recente(padrao):
    """Encontra o arquivo mais recente que combina com o padrão"""
    arquivos = glob.glob(padrao)
    if not arquivos:
        return None
    return max(arquivos, key=os.path.getctime)

def main():
    """Função principal para execução"""
    # Carregando todos os arquivos
    print("📥 Carregando arquivos...")

    try:
        # Encontra arquivos mais recentes automaticamente
        print("⏳ Procurando arquivo de histórico...")
        arquivo_historico = encontrar_arquivo_mais_recente('historico_saldo_chunks_*.csv')
        if not arquivo_historico:
            arquivo_historico = encontrar_arquivo_mais_recente('historico_saldo_chunks_*.parquet')
        
        if not arquivo_historico:
            raise FileNotFoundError("Arquivo de histórico não encontrado")
        
        print(f"✅ Arquivo histórico: {arquivo_historico}")
        
        # Carrega histórico
        if arquivo_historico.endswith('.csv'):
            df_historico = pd.read_csv(arquivo_historico)
        else:
            df_historico = pd.read_parquet(arquivo_historico)
        print(f"✅ Histórico: {len(df_historico):,} registros")
        
        # Carrega tabelas auxiliares (busca arquivos mais recentes)
        print("⏳ Procurando arquivo de produtos...")
        arquivo_produtos = encontrar_arquivo_mais_recente('produtos_*.parquet')
        if not arquivo_produtos:
            raise FileNotFoundError("Arquivo de produtos não encontrado")
        df_produtos = pd.read_parquet(arquivo_produtos)
        print(f"✅ Produtos: {len(df_produtos):,} registros")
        
        print("⏳ Procurando arquivo de códigos...")
        arquivo_codigos = encontrar_arquivo_mais_recente('produto_codigo_*.parquet')
        if not arquivo_codigos:
            raise FileNotFoundError("Arquivo de códigos não encontrado")
        df_codigos = pd.read_parquet(arquivo_codigos)
        print(f"✅ Códigos: {len(df_codigos):,} registros")
        
        print("⏳ Procurando arquivo de estoques...")
        arquivo_estoques = encontrar_arquivo_mais_recente('estoques_*.parquet')
        if not arquivo_estoques:
            raise FileNotFoundError("Arquivo de estoques não encontrado")
        df_estoques = pd.read_parquet(arquivo_estoques)
        print(f"✅ Estoques: {len(df_estoques):,} registros")
        
    except Exception as e:
        print(f"❌ Erro ao carregar arquivos: {e}")
        print("🔍 Verifique se todos os arquivos estão na pasta atual")
        return

    print("\n" + "-" * 60)
    print("🔗 Fazendo JOINs com DuckDB...")

    # Conecta no DuckDB (em memória)
    conn = duckdb.connect()

    try:
        # Registra DataFrames no DuckDB
        conn.register('historico', df_historico)
        conn.register('produtos', df_produtos)
        conn.register('codi