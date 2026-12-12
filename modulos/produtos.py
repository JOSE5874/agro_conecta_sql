"""
Módulo de cadastro de produtos agrícolas
Agro Conecta

Funcionalidades:
- Listar produtos do agricultor
- Cadastrar produtos
- Validar informações
- Verificar duplicidade
"""

import math

from flask import Blueprint, render_template, request, redirect, url_for, flash
from mysql.connector import Error

from db import consultar, consultar_um, executar


bp = Blueprint("produtos", __name__, url_prefix="/produtos")


CATEGORIAS = [
    "Hortaliças",
    "Frutas",
    "Raízes e tubérculos",
    "Grãos",
    "Laticínios"
]


UNIDADES = [
    "kg"
]


def listar_agricultores():
    return consultar(
        """
        SELECT id_agricultor, nome
        FROM agricultores
        WHERE status = 'ativo'
        ORDER BY nome
        """
    )


@bp.route("/")
def listar():

    agricultores = listar_agricultores()
    id_agricultor = request.args.get("id_agricultor", type=int)

    produtos = []
    agricultor = None

    if id_agricultor:
        agricultor = consultar_um(
            """
            SELECT id_agricultor, nome
            FROM agricultores
            WHERE id_agricultor = %s
              AND status = 'ativo'
            """,
            (id_agricultor,)
        )

        if agricultor is None:
            flash("Agricultor não encontrado ou inativo.", "erro")
            id_agricultor = None

        else:
            produtos = consultar(
                """
                SELECT
                    p.id_produto,
                    p.nome,
                    p.categoria,
                    p.unidade_padrao,
                    ap.quantidade
                FROM agricultor_produto ap
                INNER JOIN produtos p
                    ON p.id_produto = ap.id_produto
                WHERE ap.id_agricultor = %s
                ORDER BY p.nome
                """,
                (id_agricultor,)
            )

    return render_template(
        "produtos/lista.html",
        produtos=produtos,
        agricultores=agricultores,
        agricultor=agricultor,
        id_agricultor=id_agricultor
    )


@bp.route("/novo", methods=["GET", "POST"])
def novo():

    agricultores = listar_agricultores()

    if request.method == "POST":

        dados = ler_formulario()
        erro = validar(dados)

        if erro:
            flash(erro, "erro")

            return render_template(
                "produtos/form.html",
                produto=dados,
                agricultores=agricultores,
                categorias=CATEGORIAS,
                unidades=UNIDADES
            )

        try:
            agricultor = consultar_um(
                """
                SELECT id_agricultor
                FROM agricultores
                WHERE id_agricultor = %s
                  AND status = 'ativo'
                """,
                (dados["id_agricultor"],)
            )

            if agricultor is None:
                flash("Selecione um agricultor ativo.", "erro")

                return render_template(
                    "produtos/form.html",
                    produto=dados,
                    agricultores=agricultores,
                    categorias=CATEGORIAS,
                    unidades=UNIDADES
                )

            produto = consultar_um(
                """
                SELECT id_produto
                FROM produtos
                WHERE nome = %s
                  AND categoria = %s
                  AND unidade_padrao = %s
                """,
                (
                    dados["nome"],
                    dados["categoria"],
                    dados["unidade"]
                )
            )

            if produto is None:
                executar(
                    """
                    INSERT INTO produtos
                    (nome, categoria, unidade_padrao)
                    VALUES (%s, %s, %s)
                    """,
                    (
                        dados["nome"],
                        dados["categoria"],
                        dados["unidade"]
                    )
                )

                produto = consultar_um(
                    """
                    SELECT id_produto
                    FROM produtos
                    WHERE nome = %s
                      AND categoria = %s
                      AND unidade_padrao = %s
                    """,
                    (
                        dados["nome"],
                        dados["categoria"],
                        dados["unidade"]
                    )
                )

            if produto is None:
                flash("Não foi possível localizar o produto cadastrado.", "erro")

                return render_template(
                    "produtos/form.html",
                    produto=dados,
                    agricultores=agricultores,
                    categorias=CATEGORIAS,
                    unidades=UNIDADES
                )

            id_produto = produto["id_produto"]

            duplicado = consultar_um(
                """
                SELECT id_produto
                FROM agricultor_produto
                WHERE id_agricultor = %s
                  AND id_produto = %s
                """,
                (dados["id_agricultor"], id_produto)
            )

            if duplicado:
                flash(
                    "Esse agricultor já possui esse produto cadastrado.",
                    "erro"
                )

                return render_template(
                    "produtos/form.html",
                    produto=dados,
                    agricultores=agricultores,
                    categorias=CATEGORIAS,
                    unidades=UNIDADES
                )

            executar(
                """
                INSERT INTO agricultor_produto
                (
                    id_agricultor,
                    id_produto,
                    quantidade
                )
                VALUES (%s, %s, %s)
                """,
                (
                    dados["id_agricultor"],
                    id_produto,
                    float(dados["quantidade"].replace(",", "."))
                )
            )

            flash("Produto cadastrado com sucesso!", "ok")

            return redirect(
                url_for(
                    "produtos.listar",
                    id_agricultor=dados["id_agricultor"]
                )
            )

        except Error as e:
            flash(
                f"Não foi possível cadastrar o produto: {e.msg}",
                "erro"
            )

    return render_template(
        "produtos/form.html",
        produto={},
        agricultores=agricultores,
        categorias=CATEGORIAS,
        unidades=UNIDADES
    )


def ler_formulario():

    return {
        "id_agricultor": request.form.get("id_agricultor", ""),
        "nome": request.form.get("nome", "").strip(),
        "categoria": request.form.get("categoria", ""),
        "unidade": request.form.get("unidade", ""),
        "quantidade": request.form.get("quantidade", "").strip()
    }


def validar(dados):

    if not dados["id_agricultor"]:
        return "Selecione um agricultor."

    try:
        dados["id_agricultor"] = int(dados["id_agricultor"])

        if dados["id_agricultor"] <= 0:
            return "Selecione um agricultor válido."

    except ValueError:
        return "Selecione um agricultor válido."

    if not dados["nome"]:
        return "O nome do produto é obrigatório."

    if len(dados["nome"]) > 100:
        return "O nome do produto deve ter no máximo 100 caracteres."

    if dados["categoria"] not in CATEGORIAS:
        return "Selecione uma categoria válida."

    if dados["unidade"] not in UNIDADES:
        return "Selecione uma unidade de medida válida."

    if not dados["quantidade"]:
        return "A quantidade disponível é obrigatória."

    try:
        quantidade = float(dados["quantidade"].replace(",", "."))

        if not math.isfinite(quantidade) or quantidade <= 0:
            return "A quantidade deve ser maior que zero."

    except ValueError:
        return "Informe uma quantidade válida."

    return None