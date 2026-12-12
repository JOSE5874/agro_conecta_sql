"""
Módulo de cadastro de agricultores.

Funcionalidades:
- Listar agricultores
- Cadastrar agricultores
- Editar agricultores
- Inativar agricultores
- Ativar agricultores
"""

import re

from flask import Blueprint, render_template, request, redirect, url_for, flash
from mysql.connector import Error

from db import consultar, consultar_um, executar
from modulos.prefeitura import UFS


bp = Blueprint("agricultores", __name__, url_prefix="/agricultores")


TIPOS_CADASTRO = [
    "individual",
    "associacao",
    "cooperativa"
]


def limpar_documento(valor):
    """Remove caracteres não numéricos."""
    return re.sub(r"\D", "", valor or "")


def listar_agricultores():
    """Busca todos os agricultores cadastrados."""

    return consultar(
        """
        SELECT
            a.id_agricultor,
            a.tipo_cadastro,
            a.nome,
            a.cpf,
            a.caf,
            a.cnpj,
            a.telefone,
            a.email,
            COALESCE(p.municipio, a.municipio) AS municipio,
            COALESCE(p.uf, a.uf) AS uf,
            a.status
        FROM agricultores a
        LEFT JOIN prefeitura p
            ON p.id_prefeitura = a.id_prefeitura
        ORDER BY a.nome
        """
    )


def listar_prefeituras(id_prefeitura=None):
    """Prefeituras ativas (e a atual do agricultor, mesmo se inativa)."""

    return consultar(
        """
        SELECT id_prefeitura, municipio, uf
        FROM prefeitura
        WHERE status = 'ativo' OR id_prefeitura = %s
        ORDER BY municipio
        """,
        (id_prefeitura or 0,)
    )


def ler_municipio():
    """Lê o município do formulário.

    O campo id_prefeitura traz o id de uma prefeitura da lista
    ou a palavra "outro", quando o agricultor vai digitar o município.
    """

    opcao = request.form.get("id_prefeitura", "").strip()

    if opcao.isdigit():
        return {"id_prefeitura": int(opcao), "municipio": "", "uf": ""}

    return {
        "id_prefeitura": None,
        "municipio": request.form.get("municipio_digitado", "").strip(),
        "uf": request.form.get("uf_digitada", "").strip().upper(),
    }


def validar_municipio(dados):
    """Confere o município escolhido na lista ou digitado."""

    if dados["id_prefeitura"]:
        if consultar_um(
            "SELECT id_prefeitura FROM prefeitura WHERE id_prefeitura = %s",
            (dados["id_prefeitura"],)
        ) is None:
            return "O município selecionado não existe."
        return None

    if not dados["municipio"]:
        return "Escolha o município na lista ou escolha Outro e digite o nome."

    if len(dados["municipio"]) > 150:
        return "O município deve ter no máximo 150 caracteres."

    if dados["uf"] not in UFS:
        return "Escolha a UF do município digitado."

    return None


def valores_municipio(dados):
    """(id_prefeitura, municipio, uf) para salvar no banco.

    Município da lista: guarda só o id_prefeitura.
    Município digitado: guarda o nome e a UF, sem id_prefeitura.
    """

    if dados["id_prefeitura"]:
        return (dados["id_prefeitura"], None, None)

    return (None, dados["municipio"], dados["uf"])


def carregar_agricultor(id_agricultor):
    """Busca um agricultor pelo identificador."""

    return consultar_um(
        """
        SELECT *
        FROM agricultores
        WHERE id_agricultor = %s
        """,
        (id_agricultor,)
    )


def ler_formulario():
    """Recebe os dados enviados pelo formulário."""

    return {
        "tipo_cadastro": request.form.get("tipo_cadastro", "").strip(),
        "nome": request.form.get("nome", "").strip(),
        "cpf": limpar_documento(request.form.get("cpf")),
        "caf": request.form.get("caf", "").strip(),
        "cnpj": limpar_documento(request.form.get("cnpj")),
        "telefone": request.form.get("telefone", "").strip(),
        "email": request.form.get("email", "").strip(),
        **ler_municipio(),
        "cep": limpar_documento(request.form.get("cep")),
        "logradouro": request.form.get("logradouro", "").strip(),
        "numero": request.form.get("numero", "").strip(),
        "complemento": request.form.get("complemento", "").strip(),
        "bairro": request.form.get("bairro", "").strip()
    }


def validar(dados):
    """Valida os dados do agricultor."""

    if dados["tipo_cadastro"] not in TIPOS_CADASTRO:
        return "Selecione um tipo de cadastro válido."

    if not dados["nome"]:
        return "O nome é obrigatório."

    if len(dados["nome"]) > 150:
        return "O nome deve ter no máximo 150 caracteres."

    if len(dados["cpf"]) != 11:
        return "Informe um CPF com 11 números."

    if dados["caf"] and len(dados["caf"]) > 30:
        return "O CAF deve ter no máximo 30 caracteres."

    if dados["cnpj"] and len(dados["cnpj"]) != 14:
        return "O CNPJ deve ter 14 números."

    erro_municipio = validar_municipio(dados)

    if erro_municipio:
        return erro_municipio

    if dados["cep"] and len(dados["cep"]) != 8:
        return "O CEP deve ter 8 números."

    return None


def mensagem_erro(e):
    """Trata erros retornados pelo MySQL."""

    if e.errno == 1062:
        return "CPF, CAF ou CNPJ já cadastrado no sistema."

    if e.errno == 1406:
        return "Um dos campos ultrapassou o limite de caracteres permitido."

    return f"Não foi possível salvar o agricultor: {e.msg}"


def renderizar_formulario(agricultor=None, titulo="Cadastrar agricultor"):
    """Exibe o formulário de cadastro ou edição."""

    return render_template(
        "agricultores/form.html",
        agricultor=agricultor or {},
        tipos_cadastro=TIPOS_CADASTRO,
        prefeituras=listar_prefeituras((agricultor or {}).get("id_prefeitura")),
        ufs=UFS,
        titulo=titulo
    )


@bp.route("/")
def listar():
    """Lista os agricultores cadastrados."""

    agricultores = listar_agricultores()

    return render_template(
        "agricultores/lista.html",
        agricultores=agricultores
    )


@bp.route("/novo", methods=["GET", "POST"])
def novo():
    """Cadastra um novo agricultor."""

    if request.method == "POST":
        dados = ler_formulario()

        erro = validar(dados)

        if erro:
            flash(erro, "erro")
            return renderizar_formulario(dados)

        try:
            executar(
                """
                INSERT INTO agricultores (
                    tipo_cadastro,
                    nome,
                    cpf,
                    caf,
                    cnpj,
                    telefone,
                    email,
                    id_prefeitura,
                    municipio,
                    uf,
                    cep,
                    logradouro,
                    numero,
                    complemento,
                    bairro
                )
                VALUES (
                    %s, %s, %s, %s, %s, %s, %s,
                    %s, %s, %s, %s, %s, %s, %s, %s
                )
                """,
                (
                    dados["tipo_cadastro"],
                    dados["nome"],
                    dados["cpf"],
                    dados["caf"] or None,
                    dados["cnpj"] or None,
                    dados["telefone"] or None,
                    dados["email"] or None,
                    *valores_municipio(dados),
                    dados["cep"] or None,
                    dados["logradouro"] or None,
                    dados["numero"] or None,
                    dados["complemento"] or None,
                    dados["bairro"] or None
                )
            )

            flash("Agricultor cadastrado com sucesso!", "ok")
            return redirect(url_for("agricultores.listar"))

        except Error as e:
            flash(mensagem_erro(e), "erro")
            return renderizar_formulario(dados)

    return renderizar_formulario()


@bp.route("/editar/<int:id_agricultor>", methods=["GET", "POST"])
def editar(id_agricultor):
    """Edita os dados de um agricultor."""

    agricultor = carregar_agricultor(id_agricultor)

    if not agricultor:
        flash("Agricultor não encontrado.", "erro")
        return redirect(url_for("agricultores.listar"))

    if request.method == "POST":
        dados = ler_formulario()
        dados["id_agricultor"] = id_agricultor

        erro = validar(dados)

        if erro:
            flash(erro, "erro")
            return renderizar_formulario(dados, "Editar agricultor")

        try:
            executar(
                """
                UPDATE agricultores
                SET
                    tipo_cadastro = %s,
                    nome = %s,
                    cpf = %s,
                    caf = %s,
                    cnpj = %s,
                    telefone = %s,
                    email = %s,
                    id_prefeitura = %s,
                    municipio = %s,
                    uf = %s,
                    cep = %s,
                    logradouro = %s,
                    numero = %s,
                    complemento = %s,
                    bairro = %s
                WHERE id_agricultor = %s
                """,
                (
                    dados["tipo_cadastro"],
                    dados["nome"],
                    dados["cpf"],
                    dados["caf"] or None,
                    dados["cnpj"] or None,
                    dados["telefone"] or None,
                    dados["email"] or None,
                    *valores_municipio(dados),
                    dados["cep"] or None,
                    dados["logradouro"] or None,
                    dados["numero"] or None,
                    dados["complemento"] or None,
                    dados["bairro"] or None,
                    id_agricultor
                )
            )

            flash("Agricultor atualizado com sucesso!", "ok")
            return redirect(url_for("agricultores.listar"))

        except Error as e:
            flash(mensagem_erro(e), "erro")
            return renderizar_formulario(dados, "Editar agricultor")

    return renderizar_formulario(agricultor, "Editar agricultor")


@bp.route("/inativar/<int:id_agricultor>", methods=["POST"])
def inativar(id_agricultor):
    """Inativa um agricultor sem excluir seu registro."""

    agricultor = carregar_agricultor(id_agricultor)

    if not agricultor:
        flash("Agricultor não encontrado.", "erro")
        return redirect(url_for("agricultores.listar"))

    executar(
        """
        UPDATE agricultores
        SET status = 'inativo'
        WHERE id_agricultor = %s
        """,
        (id_agricultor,)
    )

    flash("Agricultor inativado com sucesso!", "ok")
    return redirect(url_for("agricultores.listar"))


@bp.route("/ativar/<int:id_agricultor>", methods=["POST"])
def ativar(id_agricultor):
    """Reativa um agricultor anteriormente inativado."""

    agricultor = carregar_agricultor(id_agricultor)

    if not agricultor:
        flash("Agricultor não encontrado.", "erro")
        return redirect(url_for("agricultores.listar"))

    executar(
        """
        UPDATE agricultores
        SET status = 'ativo'
        WHERE id_agricultor = %s
        """,
        (id_agricultor,)
    )

    flash("Agricultor ativado com sucesso!", "ok")
    return redirect(url_for("agricultores.listar"))