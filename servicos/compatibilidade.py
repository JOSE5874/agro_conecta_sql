"""
Motor de compatibilidade
Agro Conecta

Compara um agricultor com um edital e diz se ele consegue atender.

Regras:
- O agricultor precisa estar ativo.
- O edital precisa estar aberto e dentro do prazo (data de encerramento não passou).
- Se o edital exige CAF (editais.exige_caf = 1), o agricultor precisa ter CAF.
- Só contam os produtos ATIVOS do agricultor (agricultor_produto.status = 'ativo').
- Para cada produto do edital:
    * atendido: o agricultor tem o produto, na quantidade pedida
                e com preço até o preço máximo (quando os dois preços existem);
    * quantidade insuficiente: tem o produto, mas em quantidade menor;
    * preço acima do máximo: tem o produto, mas cobra mais que o máximo do edital;
    * faltante: o agricultor não tem o produto.

Situação final:
- "compativel":   atende todos os produtos e cumpre os requisitos (CAF);
- "parcial":      atende parte dos produtos (pode fornecer só uma parte);
- "incompativel": não atende nenhum produto ou não cumpre um requisito.
"""

from datetime import date
from decimal import Decimal

from db import consultar, consultar_um


def _decimal(valor):
    """Converte o valor do banco para Decimal (ou None)."""
    if valor is None:
        return None
    return Decimal(str(valor))


def verificar_compatibilidade(id_agricultor, id_edital):
    """Verifica se um agricultor atende ao edital. Devolve um dicionário."""

    resultado = {
        "id_agricultor": id_agricultor,
        "id_edital": id_edital,
        "compativel": False,
        "situacao": "incompativel",
        "mensagem": "",
        "tem_caf": False,
        "exige_caf": False,
        "requisitos_pendentes": [],
        "produtos_compativeis": [],
        "produtos_insuficientes": [],
        "produtos_preco_acima": [],
        "produtos_faltantes": [],
        "total_produtos_edital": 0,
        "percentual_atendido": 0,
    }

    # Agricultor
    agricultor = consultar_um(
        """
        SELECT id_agricultor, nome, caf, status
        FROM agricultores
        WHERE id_agricultor = %s
        """,
        (id_agricultor,),
    )

    if not agricultor:
        resultado["mensagem"] = "Agricultor não encontrado."
        return resultado

    resultado["tem_caf"] = bool(agricultor["caf"])

    # Edital
    edital = consultar_um(
        """
        SELECT id_edital, titulo, status, exige_caf, data_encerramento
        FROM editais
        WHERE id_edital = %s
        """,
        (id_edital,),
    )

    if not edital:
        resultado["mensagem"] = "Edital não encontrado."
        return resultado

    resultado["exige_caf"] = bool(edital["exige_caf"])

    if edital["status"] != "aberto":
        resultado["mensagem"] = "O edital não está aberto."
        return resultado

    if edital["data_encerramento"] < date.today():
        resultado["mensagem"] = "O prazo deste edital já terminou."
        return resultado

    # Requisitos do agricultor
    if agricultor["status"] != "ativo":
        resultado["requisitos_pendentes"].append("O cadastro do agricultor está inativo.")

    if resultado["exige_caf"] and not resultado["tem_caf"]:
        resultado["requisitos_pendentes"].append(
            "O edital exige CAF e o agricultor não tem CAF cadastrado."
        )

    # Produtos ativos do agricultor
    produtos_agricultor = consultar(
        """
        SELECT
            ap.id_produto,
            ap.quantidade,
            ap.preco_por_kg
        FROM agricultor_produto ap
        INNER JOIN produtos p
            ON p.id_produto = ap.id_produto
        WHERE ap.id_agricultor = %s
          AND ap.status = 'ativo'
          AND p.status = 'ativo'
        """,
        (id_agricultor,),
    )

    # Produtos pedidos pelo edital
    produtos_edital = consultar(
        """
        SELECT
            p.id_produto,
            p.nome,
            p.unidade_padrao,
            ep.quantidade_solicitada,
            ep.preco_maximo_kg
        FROM editais_produto ep
        INNER JOIN produtos p
            ON p.id_produto = ep.id_produto
        WHERE ep.id_edital = %s
        ORDER BY p.nome
        """,
        (id_edital,),
    )

    if not produtos_edital:
        resultado["mensagem"] = "O edital ainda não possui produtos cadastrados."
        return resultado

    resultado["total_produtos_edital"] = len(produtos_edital)

    disponiveis = {p["id_produto"]: p for p in produtos_agricultor}

    for pedido in produtos_edital:
        item = {
            "id_produto": pedido["id_produto"],
            "nome": pedido["nome"],
            "unidade": pedido["unidade_padrao"],
            "quantidade_solicitada": _decimal(pedido["quantidade_solicitada"]),
            "preco_maximo": _decimal(pedido["preco_maximo_kg"]),
        }

        meu = disponiveis.get(pedido["id_produto"])

        # Não tem o produto
        if meu is None:
            resultado["produtos_faltantes"].append(item)
            continue

        item["quantidade_disponivel"] = _decimal(meu["quantidade"])
        item["meu_preco"] = _decimal(meu["preco_por_kg"])

        # Tem, mas em quantidade menor
        if item["quantidade_disponivel"] < item["quantidade_solicitada"]:
            item["quantidade_faltante"] = (
                item["quantidade_solicitada"] - item["quantidade_disponivel"]
            )
            resultado["produtos_insuficientes"].append(item)
            continue

        # Tem, mas cobra mais que o preço máximo do edital
        if (
            item["preco_maximo"] is not None
            and item["meu_preco"] is not None
            and item["meu_preco"] > item["preco_maximo"]
        ):
            resultado["produtos_preco_acima"].append(item)
            continue

        resultado["produtos_compativeis"].append(item)

    atendidos = len(resultado["produtos_compativeis"])
    total = resultado["total_produtos_edital"]
    resultado["percentual_atendido"] = round(atendidos * 100 / total)

    # Situação final
    if resultado["requisitos_pendentes"]:
        resultado["situacao"] = "incompativel"
        resultado["mensagem"] = "Há requisitos pendentes: " + " ".join(
            resultado["requisitos_pendentes"]
        )
    elif atendidos == total:
        resultado["situacao"] = "compativel"
        resultado["compativel"] = True
        resultado["mensagem"] = "Atende a todos os produtos do edital."
    elif atendidos > 0:
        resultado["situacao"] = "parcial"
        resultado["mensagem"] = (
            f"Atende {atendidos} de {total} produtos do edital "
            "e pode participar fornecendo parte dos itens."
        )
    else:
        resultado["situacao"] = "incompativel"
        resultado["mensagem"] = "Não atende nenhum produto do edital."

    return resultado