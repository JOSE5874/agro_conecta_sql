import os


# Configurações de conexão com o MySQL.

BANCO = {
    "host": "localhost",
    "user": "root",
    "port": 3307,
    "password": "root",
    "database": "agro_conecta_sistema",
}

SECRET_KEY = "agro_conecta_chave_secreta_2026"

# Documentos das propostas (RG, CPF, CAF...)
# Os arquivos ficam nesta pasta, que NÃO vai para o GitHub (.gitignore).
PASTA_DOCUMENTOS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "uploads", "propostas")

# Quantos dias depois do encerramento do edital os arquivos são apagados.
DIAS_GUARDAR_DOCUMENTOS = 60

# Tamanho máximo de cada arquivo e de todo o envio, em MB.
TAMANHO_MAXIMO_ARQUIVO_MB = 5
TAMANHO_MAXIMO_ENVIO_MB = 40
