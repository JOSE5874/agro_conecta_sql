"""
Documentos das propostas
Agro Conecta

- salvar_documento(): guarda o arquivo enviado pelo agricultor na pasta
  uploads/propostas/<id_proposta>/ com um nome aleatório.
- limpar_documentos_vencidos(): apaga os arquivos das propostas cujo
  edital encerrou há mais de DIAS_GUARDAR_DOCUMENTOS dias.
  Os dados da proposta (produtos, valores, status) continuam no banco;
  só os documentos pessoais (RG, CPF, comprovantes...) são apagados.
"""

import os
import shutil
import time
import uuid

from config import PASTA_DOCUMENTOS, DIAS_GUARDAR_DOCUMENTOS, TAMANHO_MAXIMO_ARQUIVO_MB
from db import consultar, executar


EXTENSOES_PERMITIDAS = {"pdf", "jpg", "jpeg", "png"}


def extensao(nome_arquivo):
    if "." not in (nome_arquivo or ""):
        return ""
    return nome_arquivo.rsplit(".", 1)[1].lower()


def tamanho_arquivo(arquivo):
    """Tamanho em bytes de um arquivo enviado (sem gastar a leitura)."""
    arquivo.stream.seek(0, os.SEEK_END)
    tamanho = arquivo.stream.tell()
    arquivo.stream.seek(0)
    return tamanho


def validar_arquivo(arquivo, nome_documento):
    """Devolve a mensagem de erro, ou None se o arquivo estiver ok."""

    if extensao(arquivo.filename) not in EXTENSOES_PERMITIDAS:
        return f"{nome_documento}: envie um arquivo PDF, JPG ou PNG."

    tamanho = tamanho_arquivo(arquivo)
    if tamanho == 0:
        return f"{nome_documento}: o arquivo está vazio."
    if tamanho > TAMANHO_MAXIMO_ARQUIVO_MB * 1024 * 1024:
        return f"{nome_documento}: o arquivo deve ter no máximo {TAMANHO_MAXIMO_ARQUIVO_MB} MB."

    return None


def pasta_da_proposta(id_proposta):
    return os.path.join(PASTA_DOCUMENTOS, str(int(id_proposta)))


def salvar_documento(id_proposta, tipo, arquivo):
    """Salva o arquivo no disco e registra no banco."""

    pasta = pasta_da_proposta(id_proposta)
    os.makedirs(pasta, exist_ok=True)

    # Nome aleatório: o nome original pode ter acentos, espaços ou "../"
    nome_salvo = f"{uuid.uuid4().hex}.{extensao(arquivo.filename)}"
    tamanho = tamanho_arquivo(arquivo)
    arquivo.save(os.path.join(pasta, nome_salvo))

    executar(
        """
        INSERT INTO proposta_documentos
            (id_proposta, tipo, nome_original, arquivo, tamanho)
        VALUES (%s, %s, %s, %s, %s)
        """,
        (id_proposta, tipo, arquivo.filename[:255], nome_salvo, tamanho),
    )


def apagar_arquivos_da_proposta(id_proposta):
    shutil.rmtree(pasta_da_proposta(id_proposta), ignore_errors=True)


def limpar_documentos_vencidos():
    """Apaga os documentos das propostas de editais encerrados há muito tempo.

    Devolve quantas propostas tiveram os documentos apagados.
    """

    propostas = consultar(
        """
        SELECT pr.id_proposta
        FROM propostas pr
        INNER JOIN editais e
            ON e.id_edital = pr.id_edital
        WHERE pr.documentos_excluidos_em IS NULL
          AND DATE_ADD(e.data_encerramento, INTERVAL %s DAY) < CURDATE()
        """,
        (DIAS_GUARDAR_DOCUMENTOS,),
    )

    for proposta in propostas:
        apagar_arquivos_da_proposta(proposta["id_proposta"])
        executar(
            "DELETE FROM proposta_documentos WHERE id_proposta = %s",
            (proposta["id_proposta"],),
        )
        executar(
            "UPDATE propostas SET documentos_excluidos_em = NOW() WHERE id_proposta = %s",
            (proposta["id_proposta"],),
        )

    return len(propostas)


# A limpeza roda sozinha no máximo 1 vez por hora,
# quando alguém abre qualquer página do sistema (ver app.py).
_ultima_limpeza = 0


def limpar_se_precisar():
    global _ultima_limpeza

    agora = time.time()
    if agora - _ultima_limpeza < 3600:
        return

    _ultima_limpeza = agora
    try:
        limpar_documentos_vencidos()
    except Exception as erro:  # a limpeza nunca pode derrubar a página
        print(f"[Agro Conecta] Erro ao limpar documentos vencidos: {erro}")
