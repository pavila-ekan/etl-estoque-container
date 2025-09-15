import pandas as pd
from config_mysql import get_engine
from datetime import datetime
import time

print("🚀 Extraindo histórico em pedaços...")

# Configuração dos chunks
CHUNK_SIZE = 25000   # 25 mil registros por vez
MAX_CHUNKS = 100     # Máximo 100 chunks

def extrair_chunk(offset, chunk_size, chunk_num):
    """Extrai um pedaço da tabela"""
    print(f"\n📦 Chunk {chunk_num}: registros {offset:,} até {offset + chunk_size:,}")
    
    query = f"""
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
        LIMIT {chunk_size} OFFSET {offset}
    """
    
    try:
        print(f"⏳ Executando chunk {chunk_num}...")
        df = pd.read_sql(query, con=get_engine())
        
        if len(df) == 0:
            print(f"✅ Chunk {chunk_num}: Nenhum registro (fim dos dados)")
            return df, True  # Fim dos dados
        
        print(f"✅ Chunk {chunk_num}: {len(df):,} registros extraídos")
        return df, False
        
    except Exception as e:
        print(f"❌ Erro no chunk {chunk_num}: {e}")
        return None, True

def main():
    """Função principal para execução"""
    # Executar extração em chunks
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    todos_chunks = []
    chunk_num = 1
    
    print(f"📊 Extraindo em chunks de {CHUNK_SIZE:,} registros...")
    print(f"🎯 Máximo de {MAX_CHUNKS} chunks = {MAX_CHUNKS * CHUNK_SIZE:,} registros")
    
    for i in range(MAX_CHUNKS):
        offset = i * CHUNK_SIZE
        
        df_chunk, fim_dados = extrair_chunk(offset, CHUNK_SIZE, chunk_num)
        
        if df_chunk is not None and len(df_chunk) > 0:
            todos_chunks.append(df_chunk)
            print(f"💾 Chunk {chunk_num} adicionado à memória")
        
        if fim_dados:
            print(f"🏁 Fim dos dados no chunk {chunk_num}")
            break
        
        chunk_num += 1
        time.sleep(1)  # Pausa 1 segundo entre chunks
    
    # Combinar todos os chunks
    if todos_chunks:
        print(f"\n🔗 Combinando {len(todos_chunks)} chunks...")
        df_final = pd.concat(todos_chunks, ignore_index=True)
        
        # Salvar arquivo final
        arquivo_final = f"historico_saldo_chunks_{timestamp}.parquet"
        df_final.to_parquet(arquivo_final, index=False)
        
        print(f"\n✅ SUCESSO!")
        print(f"📁 Arquivo: {arquivo_final}")
        print(f"📊 Total de registros: {len(df_final):,}")
        print(f"📅 Período: {df_final['data'].min()} até {df_final['data'].max()}")
        
    else:
        print("\n❌ Nenhum chunk foi extraído com sucesso")

if __name__ == "__main__":
    main()