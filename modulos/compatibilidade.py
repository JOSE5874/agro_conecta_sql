"""
Módulo de compatibilidade
Agro Conecta

Funcionalidades:
- Consultar um edital.
- Listar agricultores ativos.
- Verificar a compatibilidade de cada agricultor.
- Reunir os resultados para apresentação.
"""

from flask import Blueprint, render_template, abort

from db import consultar, consultar_um
from servicos.compatibilidade import verificar_compatibilidade


bp = Blueprint(
    "compatibilidade",
    __name__,
    url_prefix="/compatibilidade"
)


@bp.route("/edital/<int:id_edital>")
def analisar_edital(id_edital):
    """Analisa a compatibilidade dos agricultores com um edital."""

    # Busca os dados do edital.
    edital = consultar_um(
        """
        SELECT
            e.id_edital,
            e.titulo,
            e.descricao,
            e.data_abertura,
            e.data_encerramento,
            e.status,
            e.exige_caf,
            p.municipio,
            p.uf
        FROM editais e
        INNER JOIN prefeitura p
            ON p.id_prefeitura = e.id_prefeitura
        WHERE e.id_edital = %s
        """,
        (id_edital,)
    )

    if not edital:
        abort(404)

    # Busca todos os agricultores ativos.
    # O município vem da prefeitura ou do que o agricultor digitou.
    agricultores = consultar(
        """
        SELECT
            a.id_agricultor,
            a.nome,
            a.tipo_cadastro,
            COALESCE(p.municipio, a.municipio) AS municipio,
            COALESCE(p.uf, a.uf) AS uf
        FROM agricultores a
        LEFT JOIN prefeitura p
            ON p.id_prefeitura = a.id_prefeitura
        WHERE a.status = 'ativo'
        ORDER BY a.nome
        """
    )

    resultados = []

    # Executa o motor para cada agricultor.
    for agricultor in agricultores:
        resultado = verificar_compatibilidade(
            agricultor["id_agricultor"],
            id_edital
        )

        resultado["nome_agricultor"] = agricultor["nome"]
        resultado["tipo_cadastro"] = agricultor["tipo_cadastro"]
        resultado["municipio"] = agricultor["municipio"]
        resultado["uf"] = agricultor["uf"]

        resultados.append(resultado)

    # Calcula os totais.
    total_agricultores = len(resultados)

    total_compativeis = sum(
        1 for resultado in resultados
        if resultado["compativel"]
    )

    total_parciais = sum(
        1 for resultado in resultados
        if resultado["situacao"] == "parcial"
    )

    total_incompativeis = (
        total_agricultores - total_compativeis - total_parciais
    )

    # Compatíveis primeiro, depois parciais, depois os demais.
    ordem = {"compativel": 0, "parcial": 1, "incompativel": 2}
    resultados.sort(key=lambda r: (ordem[r["situacao"]], r["nome_agricultor"]))

    return render_template(
        "compatibilidade/lista.html",
        edital=edital,
        resultados=resultados,
        total_agricultores=total_agricultores,
        total_compativeis=total_compativeis,
        total_parciais=total_parciais,
        total_incompativeis=total_incompativeis
    )