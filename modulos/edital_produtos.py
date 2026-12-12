
"""
Módulo de produtos solicitados por edital
Agro Conecta

Funcionalidades:
- Listar produtos solicitados em um edital
- Adicionar produtos ao edital
- Informar a quantidade solicitada
- Remover produtos do edital
"""

from decimal import Decimal, InvalidOperation

from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    url_for,
    flash
)

from mysql.connector import Error

from db import consultar, consultar_um, executar


bp = Blueprint(
    "edital_produtos",
    __name__,
    url_prefix="/editais/<int:id_edital>/produtos"
)


@bp.route("/", methods=["GET", "POST"])
def listar(id_edital):

    # Buscar edital
    edital = consultar_um(
        """
        SELECT id_edital, titulo, status
        FROM editais
        WHERE id_edital = %s
        """,
        (id_edital,)
    )

    if edital is None:
        flash("Edital não encontrado.", "erro")
        return redirect(url_for("editais.listar"))

    if edital["status"] != "aberto":
        flash(
            "Só é possível alterar produtos de editais abertos.",
            "erro"
        )
        return redirect(url_for("editais.listar"))

    # Adicionar produto ao edital
    if request.method == "POST":

        id_produto = request.form.get(
            "id_produto", ""
        ).strip()

        quantidade = request.form.get(
            "quantidade_solicitada", ""
        ).strip()

        preco_maximo = request.form.get(
            "preco_maximo_kg", ""
        ).strip()

        try:
            id_produto = int(id_produto)

            quantidade = Decimal(
                quantidade.replace(",", ".")
            )

            if (
                id_produto <= 0
                or quantidade <= 0
                or quantidade.as_tuple().exponent < -2
                or quantidade > Decimal("99999999.99")
            ):
                raise ValueError

            # Preço máximo por kg é opcional
            if preco_maximo:
                preco_maximo = Decimal(preco_maximo.replace(",", "."))

                if (
                    preco_maximo <= 0
                    or preco_maximo.as_tuple().exponent < -2
                    or preco_maximo > Decimal("99999999.99")
                ):
                    raise ValueError
            else:
                preco_maximo = None

        except (ValueError, InvalidOperation):
            flash(
                "Selecione um produto e informe uma quantidade (e um preço, se usar) maior que zero.",
                "erro"
            )

            return redirect(
                url_for(
                    "edital_produtos.listar",
                    id_edital=id_edital
                )
            )

        # Verificar se produto existe
        produto = consultar_um(
            """
            SELECT id_produto
            FROM produtos
            WHERE id_produto = %s
            """,
            (id_produto,)
        )

        if produto is None:
            flash("Produto não encontrado.", "erro")

            return redirect(
                url_for(
                    "edital_produtos.listar",
                    id_edital=id_edital
                )
            )

        # Verificar se produto já está cadastrado no edital
        existente = consultar_um(
            """
            SELECT id_produto
            FROM editais_produto
            WHERE id_edital = %s
              AND id_produto = %s
            """,
            (id_edital, id_produto)
        )

        if existente:
            flash(
                "Esse produto já está cadastrado neste edital.",
                "erro"
            )

            return redirect(
                url_for(
                    "edital_produtos.listar",
                    id_edital=id_edital
                )
            )

        # Inserir produto
        try:
            executar(
                """
                INSERT INTO editais_produto
                (
                    id_edital,
                    id_produto,
                    quantidade_solicitada,
                    preco_maximo_kg
                )
                VALUES (%s, %s, %s, %s)
                """,
                (
                    id_edital,
                    id_produto,
                    str(quantidade),
                    str(preco_maximo) if preco_maximo is not None else None
                )
            )

            flash(
                "Produto adicionado ao edital com sucesso!",
                "ok"
            )

        except Error:
            flash(
                "Não foi possível adicionar o produto ao edital.",
                "erro"
            )

        return redirect(
            url_for(
                "edital_produtos.listar",
                id_edital=id_edital
            )
        )

    # Listar produtos do edital
    produtos_edital = consultar(
        """
        SELECT
            p.id_produto,
            p.nome,
            p.categoria,
            p.unidade_padrao,
            ep.quantidade_solicitada,
            ep.preco_maximo_kg
        FROM editais_produto ep
        INNER JOIN produtos p
            ON p.id_produto = ep.id_produto
        WHERE ep.id_edital = %s
        ORDER BY p.nome
        """,
        (id_edital,)
    )

    # Listar catálogo de produtos
    catalogo = consultar(
        """
        SELECT
            id_produto,
            nome,
            categoria,
            unidade_padrao
        FROM produtos
        WHERE status = 'ativo'
        ORDER BY nome
        """
    )

    return render_template(
        "editais/produtos.html",
        edital=edital,
        produtos_edital=produtos_edital,
        catalogo=catalogo,
        id_edital=id_edital
    )


# Remover produto do edital
@bp.route("/remover/<int:id_produto>", methods=["POST"])
def remover(id_edital, id_produto):

    edital = consultar_um(
        """
        SELECT id_edital, status
        FROM editais
        WHERE id_edital = %s
        """,
        (id_edital,)
    )

    if edital is None:
        flash("Edital não encontrado.", "erro")

    elif edital["status"] != "aberto":
        flash(
            "Não é possível alterar um edital que não está aberto.",
            "erro"
        )

    else:
        try:
            executar(
                """
                DELETE FROM editais_produto
                WHERE id_edital = %s
                  AND id_produto = %s
                """,
                (id_edital, id_produto)
            )

            flash(
                "Produto removido do edital.",
                "ok"
            )

        except Error:
            flash(
                "Não foi possível remover o produto.",
                "erro"
            )

    return redirect(
        url_for(
            "edital_produtos.listar",
            id_edital=id_edital
        )
    )
