
"""Módulo do squad: prefeitura (listar, incluir, editar e ver escolas).
 
Criado a partir de modulos/modelo_modulo.py, seguindo o exemplo de produtores.py.
"""
import re

from flask import Blueprint, render_template, request, redirect, url_for, flash
from mysql.connector import Error

from db import consultar, consultar_um, executar

# Passo 2: nome do Blueprint e url_prefix (sem acento, minúsculo)
bp = Blueprint("prefeitura", __name__, url_prefix="/prefeitura")

UFS = [
    "AC", "AL", "AP", "AM", "BA", "CE", "DF", "ES", "GO", "MA", "MT", "MS", "MG", "PA",
    "PB", "PR", "PE", "PI", "RJ", "RN", "RS", "RO", "RR", "SC", "SP", "SE", "TO",
]


@bp.route("/")
def listar():
    # Passo 3: consulta na tabela do módulo
    # (se a turma fez a VIEW do encontro 9, troque "prefeitura" pelo nome da VIEW)
    itens = consultar(
        "SELECT p.id_prefeitura, p.razao_social, p.cnpj, p.municipio, p.uf, "
        "p.secretaria_responsavel, p.telefone, p.email_institucional, p.status, "
        "(SELECT COUNT(*) FROM escolas e WHERE e.id_prefeitura = p.id_prefeitura) AS total_escolas "
        "FROM prefeitura p ORDER BY p.razao_social"
    )
    return render_template("prefeitura/lista.html", itens=itens)


@bp.route("/<int:id_prefeitura>/escolas")
def escolas(id_prefeitura):
    """Mostra as escolas que pertencem a esta prefeitura."""
    prefeitura = consultar_um(
        "SELECT id_prefeitura, razao_social, municipio, uf, status "
        "FROM prefeitura WHERE id_prefeitura = %s",
        (id_prefeitura,),
    )
    if prefeitura is None:
        flash("Prefeitura não encontrada.", "erro")
        return redirect(url_for("prefeitura.listar"))
    escolas = consultar(
        "SELECT id, nome, codigo_inep, tipo_escola, nivel_ensino, cidade, UF AS uf, telefone "
        "FROM escolas WHERE id_prefeitura = %s ORDER BY nome",
        (id_prefeitura,),
    )
    return render_template("prefeitura/escolas.html", prefeitura=prefeitura, escolas=escolas)


@bp.route("/<int:id_prefeitura>/escolas/nova", methods=["GET", "POST"])
def nova_escola(id_prefeitura):
    """Cadastra uma escola vinculada à prefeitura selecionada."""

    prefeitura = consultar_um(
        "SELECT id_prefeitura, razao_social, municipio, uf "
        "FROM prefeitura WHERE id_prefeitura = %s",
        (id_prefeitura,),
    )

    if prefeitura is None:
        flash("Prefeitura não encontrada.", "erro")
        return redirect(url_for("prefeitura.listar"))

    if request.method == "POST":
        dados = {
            "nome": request.form.get("nome", "").strip(),
            "cnpj": request.form.get("cnpj", "").strip() or None,
            "codigo_inep": request.form.get("codigo_inep", "").strip() or None,
            "tipo_escola": request.form.get("tipo_escola", "").strip() or None,
            "nivel_ensino": request.form.get("nivel_ensino", "").strip() or None,
            "telefone": request.form.get("telefone", "").strip() or None,
            "email": request.form.get("email", "").strip() or None,
            "cep": request.form.get("cep", "").strip() or None,
            "endereco": request.form.get("endereco", "").strip() or None,
            "numero": request.form.get("numero", "").strip() or None,
            "complemento": request.form.get("complemento", "").strip() or None,
            "bairro": request.form.get("bairro", "").strip() or None,
        }

        if not dados["nome"]:
            flash("O nome da escola é obrigatório.", "erro")
            return render_template(
                "prefeitura/form_escola.html",
                prefeitura=prefeitura,
                escola=dados,
            )

        try:
            executar(
                "INSERT INTO escolas ("
                "id_prefeitura, nome, cnpj, codigo_inep, tipo_escola, "
                "nivel_ensino, telefone, email, cep, endereco, numero, "
                "complemento, bairro, cidade, UF"
                ") VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)",
                (
                    id_prefeitura,
                    dados["nome"],
                    dados["cnpj"],
                    dados["codigo_inep"],
                    dados["tipo_escola"],
                    dados["nivel_ensino"],
                    dados["telefone"],
                    dados["email"],
                    dados["cep"],
                    dados["endereco"],
                    dados["numero"],
                    dados["complemento"],
                    dados["bairro"],
                    prefeitura["municipio"],
                    prefeitura["uf"],
                ),
            )

            flash("Escola cadastrada com sucesso.", "ok")
            return redirect(
                url_for("prefeitura.escolas", id_prefeitura=id_prefeitura)
            )

        except Error as e:
            flash(f"Não foi possível cadastrar a escola: {e.msg}", "erro")
            return render_template(
                "prefeitura/form_escola.html",
                prefeitura=prefeitura,
                escola=dados,
            )

    return render_template(
        "prefeitura/form_escola.html",
        prefeitura=prefeitura,
        escola={},
    )


@bp.route("/nova", methods=["GET", "POST"])
def nova():
    if request.method == "POST":
        dados = ler_formulario()
        erro = validar(dados)
        if erro:
            flash(erro, "erro")
            return render_template("prefeitura/form.html", prefeitura=dados, ufs=UFS)
        try:
            executar(
                "INSERT INTO prefeitura (cnpj, razao_social, municipio, codigo_ibge, uf, "
                "secretaria_responsavel, cep, logradouro, numero, complemento, bairro, "
                "telefone, email_institucional) "
                "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)",
                valores(dados),
            )
            flash("Prefeitura cadastrada.", "ok")
            return redirect(url_for("prefeitura.listar"))
        except Error as e:
            flash(mensagem_erro(e), "erro")
            return render_template("prefeitura/form.html", prefeitura=dados, ufs=UFS)
    return render_template("prefeitura/form.html", prefeitura={}, ufs=UFS)


@bp.route("/<int:id_prefeitura>/editar", methods=["GET", "POST"])
def editar(id_prefeitura):
    prefeitura = consultar_um(
        "SELECT * FROM prefeitura WHERE id_prefeitura = %s", (id_prefeitura,)
    )
    if prefeitura is None:
        flash("Prefeitura não encontrada.", "erro")
        return redirect(url_for("prefeitura.listar"))
    if request.method == "POST":
        dados = ler_formulario()
        dados["id_prefeitura"] = id_prefeitura
        erro = validar(dados)
        if erro:
            flash(erro, "erro")
            return render_template("prefeitura/form.html", prefeitura=dados, ufs=UFS)
        try:
            executar(
                "UPDATE prefeitura SET cnpj = %s, razao_social = %s, municipio = %s, "
                "codigo_ibge = %s, uf = %s, secretaria_responsavel = %s, cep = %s, "
                "logradouro = %s, numero = %s, complemento = %s, bairro = %s, "
                "telefone = %s, email_institucional = %s "
                "WHERE id_prefeitura = %s",
                valores(dados) + (id_prefeitura,),
            )
            flash("Prefeitura atualizada.", "ok")
            return redirect(url_for("prefeitura.listar"))
        except Error as e:
            flash(mensagem_erro(e), "erro")
            return render_template("prefeitura/form.html", prefeitura=dados, ufs=UFS)
    return render_template("prefeitura/form.html", prefeitura=prefeitura, ufs=UFS)


def so_numeros(texto):
    """Tira pontos, traços, barras e espaços: '12.345.678/0001-99' -> '12345678000199'."""
    return re.sub(r"\D", "", texto)


def ler_formulario():
    f = request.form
    return {
        "cnpj": so_numeros(f.get("cnpj", "")),
        "razao_social": f.get("razao_social", "").strip(),
        "municipio": f.get("municipio", "").strip(),
        "codigo_ibge": so_numeros(f.get("codigo_ibge", "")),
        "uf": f.get("uf", ""),
        "secretaria_responsavel": f.get("secretaria_responsavel", "").strip(),
        "cep": so_numeros(f.get("cep", "")),
        "logradouro": f.get("logradouro", "").strip(),
        "numero": f.get("numero", "").strip(),
        "complemento": f.get("complemento", "").strip(),
        "bairro": f.get("bairro", "").strip(),
        "telefone": f.get("telefone", "").strip(),
        "email_institucional": f.get("email_institucional", "").strip(),
    }


def valores(dados):
    """Valores na ordem das colunas do INSERT/UPDATE. Campos opcionais vazios viram NULL."""
    return (
        dados["cnpj"], dados["razao_social"], dados["municipio"], dados["codigo_ibge"],
        dados["uf"], dados["secretaria_responsavel"], dados["cep"], dados["logradouro"],
        dados["numero"] or None, dados["complemento"] or None, dados["bairro"],
        dados["telefone"] or None, dados["email_institucional"],
    )


def validar(dados):
    if len(dados["cnpj"]) != 14:
        return "O CNPJ deve ter 14 números."
    if not dados["razao_social"]:
        return "A razão social é obrigatória."
    if not dados["municipio"]:
        return "O município é obrigatório."
    if len(dados["codigo_ibge"]) != 7:
        return "O código IBGE deve ter 7 números."
    if dados["uf"] not in UFS:
        return "Escolha a UF."
    if not dados["secretaria_responsavel"]:
        return "A secretaria responsável é obrigatória."
    if len(dados["cep"]) != 8:
        return "O CEP deve ter 8 números."
    if not dados["logradouro"]:
        return "O logradouro é obrigatório."
    if not dados["bairro"]:
        return "O bairro é obrigatório."
    if "@" not in dados["email_institucional"]:
        return "Informe um e-mail institucional válido."
    return None


def mensagem_erro(e):
    # 1062 = valor repetido em coluna UNIQUE (cnpj ou codigo_ibge)
    if e.errno == 1062:
        if "cnpj" in e.msg:
            return "Já existe uma prefeitura com este CNPJ."
        if "codigo_ibge" in e.msg:
            return "Já existe uma prefeitura com este código IBGE."
        return "Já existe uma prefeitura com estes dados."
    return f"Não foi possível salvar: {e.msg}"
