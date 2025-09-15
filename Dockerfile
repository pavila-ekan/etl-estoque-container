FROM python:3.11-slim

# Definir diretório de trabalho
WORKDIR /app

# Instalar dependências do sistema para MySQL
RUN apt-get update && apt-get install -y \
    gcc \
    pkg-config \
    default-libmysqlclient-dev \
    && rm -rf /var/lib/apt/lists/*

# Copiar requirements e instalar dependências Python
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copiar scripts
COPY scripts/ ./scripts/

# Criar diretórios para dados e logs
RUN mkdir -p /app/data/input /app/data/output /app/logs

# Criar usuário não-root para segurança
RUN useradd -m -u 1000 etluser && chown -R etluser:etluser /app
USER etluser

# Comando padrão
CMD ["python", "scripts/main.py"]