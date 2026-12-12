
"""
Módulo de editais
Agro Conecta

Funcionalidades:
- Listar editais.
- Cadastrar editais.
- Editar editais.
- Cancelar editais.
- Vincular editais às prefeituras.
"""

from datetime import date

from flask import Blueprint, render_template, request, redirect, url_for, flash
from mysql.connector import Error

from db import consultar, consultar_um, executar


bp = Blueprint("editais", __name__, url_prefix="/editais")


def listar_prefeituras(id_prefeitura=None):
    """Busca as prefeituras disponíveis para vincular aos editais."""

    if id_prefeitura:
        return consultar(
            """
            SELECT id_prefeitura, razao_social, municipio, uf
            FROM prefeitura
            WHERE status = 'ativo' OR id_prefeitura = %s
            ORDER BY razao_social
            """,
            (id_prefeitura,),
        )

    return consultar(
        """
        SELECT id_prefeitura, razao_social, municipio, uf
        FROM prefeitura
        WHERE status = 'ativo'
        ORDER BY razao_social
        """
    )


@bp.route("/")
def listar():
    """Lista os editais cadastrados."""

    itens = consultar(
        """
        SELECT
            e.id_edital,
            e.id_prefeitura,
            e.titulo,
            e.descricao,
            e.telefone,
            e.data_abertura,
            e.data_encerramento,
            e.exige_caf,
            e.status,
            p.razao_social,
            p.municipio,
            p.uf
        FROM editais e
        INNER JOIN prefeitura p
            ON e.id_prefeitura = p.id_prefeitura
        ORDER BY e.data_abertura DESC
        """
    )

    return render_template("editais/lista.html", itens=itens)


@bp.route("/novo", methods=["GET", "POST"])
def novo():
    """Cadastra um novo edital."""

    prefeituras = listar_prefeituras()

    if request.method == "POST":
        dados = ler_formulario()
        erro = validar(dados)

        if erro:
            flash(erro, "erro")

            return render_template(
                "editais/form.html",
                edital=dados,
                prefeituras=prefeituras,
            )

        try:
            executar(
                """
                INSERT INTO editais (
                    id_prefeitura,
                    titulo,
                    descricao,
                    telefone,
                    data_abertura,
                    data_encerramento,
                    exige_caf,
                    status
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, 'aberto')
                """,
                valores(dados),
            )

            flash("Edital cadastrado com sucesso.", "ok")
            return redirect(url_for("editais.listar"))

        except Error as e:
            flash(mensagem_erro(e), "erro")

            return render_template(
                "editais/form.html",
                edital=dados,
                prefeituras=prefeituras,
            )

    return render_template(
        "editais/form.html",
        edital={"exige_caf": 1},
        prefeituras=prefeituras,
    )


@bp.route("/<int:id_edital>/editar", methods=["GET", "POST"])
def editar(id_edital):
    """Edita um edital cadastrado."""

    edital = consultar_um(
        "SELECT * FROM editais WHERE id_edital = %s",
        (id_edital,),
    )

    if edital is None:
        flash("Edital não encontrado.", "erro")
        return redirect(url_for("editais.listar"))

    prefeituras = listar_prefeituras(edital["id_prefeitura"])

    if request.method == "POST":
        dados = ler_formulario()
        erro = validar(dados)

        if erro:
            flash(erro, "erro")
            dados["id_edital"] = id_edital

            return render_template(
                "editais/form.html",
                edital=dados,
                prefeituras=prefeituras,
            )

        try:
            executar(
                """
                UPDATE editais
                SET
                    id_prefeitura = %s,
                    titulo = %s,
                    descricao = %s,
                    telefone = %s,
                    data_abertura = %s,
                    data_encerramento = %s,
                    exige_caf = %s
                WHERE id_edital = %s
                """,
                valores(dados) + (id_edital,),
            )

            flash("Edital atualizado com sucesso.", "ok")
            return redirect(url_for("editais.listar"))

        except Error as e:
            flash(mensagem_erro(e), "erro")
            dados["id_edital"] = id_edital

            return render_template(
                "editais/form.html",
                edital=dados,
                prefeituras=prefeituras,
            )

    return render_template(
        "editais/form.html",
        edital=edital,
        prefeituras=prefeituras,
    )


@bp.route("/<int:id_edital>/inativar", methods=["POST"])
def inativar(id_edital):
    """Cancela um edital sem excluir seu registro."""

    edital = consultar_um(
        "SELECT id_edital FROM editais WHERE id_edital = %s",
        (id_edital,),
    )

    if edital is None:
        flash("Edital não encontrado.", "erro")
        return redirect(url_for("editais.listar"))

    executar(
        """
        UPDATE editais
        SET status = 'cancelado'
        WHERE id_edital = %s
        """,
        (id_edital,),
    )

    flash("Edital cancelado com sucesso.", "ok")
    return redirect(url_for("editais.listar"))


def ler_formulario():
    """Recebe os dados enviados pelo formulário."""

    f = request.form

    try:
        id_prefeitura = int(f.get("id_prefeitura", ""))
    except (ValueError, TypeError):
        id_prefeitura = None

    return {
        "id_prefeitura": id_prefeitura,
        "titulo": f.get("titulo", "").strip(),
        "descricao": f.get("descricao", "").strip(),
        "telefone": f.get("telefone", "").strip(),
        "data_abertura": f.get("data_abertura", "").strip(),
        "data_encerramento": f.get("data_encerramento", "").strip(),
        # Caixa marcada = exige CAF (1); desmarcada = não exige (0)
        "exige_caf": 1 if f.get("exige_caf") else 0,
    }


def valores(dados):
    """Organiza os valores para INSERT e UPDATE."""

    return (
        dados["id_prefeitura"],
        dados["titulo"],
        dados["descricao"] or None,
        dados["telefone"] or None,
        dados["data_abertura"],
        dados["data_encerramento"],
        dados["exige_caf"],
    )


def validar(dados):
    """Valida os dados do edital."""

    if not dados["id_prefeitura"]:
        return "Selecione uma prefeitura."

    prefeitura = consultar_um(
        """
        SELECT id_prefeitura
        FROM prefeitura
        WHERE id_prefeitura = %s
        """,
        (dados["id_prefeitura"],),
    )

    if prefeitura is None:
        return "A prefeitura selecionada não existe."

    if not dados["titulo"]:
        return "O título do edital é obrigatório."

    if len(dados["titulo"]) > 150:
        return "O título deve ter no máximo 150 caracteres."

    if not dados["data_abertura"]:
        return "A data de abertura é obrigatória."

    if not dados["data_encerramento"]:
        return "A data de encerramento é obrigatória."

    try:
        abertura = date.fromisoformat(dados["data_abertura"])
        encerramento = date.fromisoformat(dados["data_encerramento"])
    except ValueError:
        return "Informe datas válidas."

    if encerramento < abertura:
        return "A data de encerramento não pode ser anterior à abertura."

    return None


def mensagem_erro(e):
    """Trata erros retornados pelo MySQL."""

    if e.errno == 1452:
        return "A prefeitura informada não existe."

    if e.errno == 1406:
        return "Um dos campos ultrapassou o limite de caracteres permitido."

    return f"Não foi possível salvar o edital: {e.msg}"
