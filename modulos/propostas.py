"""
Propostas dos agricultores
Agro Conecta

Parte do agricultor (usada pela Área do Agricultor):
- produtos_do_edital(): produtos que o edital pede, para montar a tabela da proposta;
- proposta_do_agricultor(): a proposta que ele já enviou (ou None);
- ler_proposta(): lê e valida o formulário e os arquivos;
- salvar_proposta(): grava a proposta, os produtos e os documentos.

Parte da prefeitura (Área do Administrador):
- /propostas/edital/<id_edital>      -> propostas recebidas no edital
- /propostas/<id_proposta>           -> detalhes, documentos e análise
- /propostas/documento/<id_documento> -> abrir/baixar um documento
"""

from datetime import timedelta
from decimal import Decimal, InvalidOperation

from flask import (
    Blueprint, render_template, request, redirect, url_for, flash, send_from_directory, abort
)

from config import DIAS_GUARDAR_DOCUMENTOS
from db import consultar, consultar_um, executar
from servicos.documentos import (
    validar_arquivo, salvar_documento, pasta_da_proposta,
    apagar_arquivos_da_proposta, limpar_documentos_vencidos,
)


bp = Blueprint("propostas", __name__, url_prefix="/propostas")


# Documentos pedidos no edital: (campo do formulário, nome, obrigatório?)
# O CAF vira obrigatório quando o edital exige CAF.
DOCUMENTOS = [
    ("rg", "RG (Registro Geral)", True),
    ("cpf", "CPF (Cadastro de Pessoa Física)", True),
    ("comprovante_residencia", "Comprovante de residência atualizado", True),
    ("caf", "CAF (Cadastro Nacional da Agricultura Familiar)", False),
    ("comprovante_atividade", "Comprovante da atividade de agricultor familiar", False),
    ("declaracao_producao", "Declaração de produção própria", False),
    ("certidao_fiscal", "Certidão de regularidade fiscal", False),
    ("regularidade_federal", "Comprovante de regularidade com a Fazenda Federal", False),
    ("outros", "Outros documentos previstos no edital", False),
]

NOMES_DOCUMENTOS = {campo: nome for campo, nome, _ in DOCUMENTOS}

STATUS_PROPOSTA = {
    "enviada": "Enviada",
    "em_analise": "Em análise",
    "aprovada": "Aprovada",
    "reprovada": "Reprovada",
}


def documento_obrigatorio(campo, obrigatorio, edital):
    return obrigatorio or (campo == "caf" and edital["exige_caf"])


def data_exclusao_documentos(edital):
    """Dia a partir do qual os documentos são apagados."""
    return edital["data_encerramento"] + timedelta(days=DIAS_GUARDAR_DOCUMENTOS + 1)


# ---------------------------------------------------------------------
# Parte do agricultor
# ---------------------------------------------------------------------

def produtos_do_edital(id_edital, id_agricultor):
    """Produtos do edital, já com o que o agricultor tem cadastrado."""

    return consultar(
        """
        SELECT
            ep.id_produto, ep.quantidade_solicitada, ep.preco_maximo_kg,
            p.nome, p.unidade_padrao AS unidade,
            ap.quantidade AS minha_quantidade,
            ap.preco_por_kg AS meu_preco
        FROM editais_produto ep
        INNER JOIN produtos p
            ON p.id_produto = ep.id_produto
        LEFT JOIN agricultor_produto ap
            ON ap.id_produto = ep.id_produto
           AND ap.id_agricultor = %s
           AND ap.status = 'ativo'
        WHERE ep.id_edital = %s
        ORDER BY p.nome
        """,
        (id_agricultor, id_edital),
    )


def proposta_do_agricultor(id_edital, id_agricultor):
    proposta = consultar_um(
        "SELECT * FROM propostas WHERE id_edital = %s AND id_agricultor = %s",
        (id_edital, id_agricultor),
    )
    if proposta:
        proposta["itens"] = itens_da_proposta(proposta["id_proposta"])
        proposta["documentos"] = documentos_da_proposta(proposta["id_proposta"])
    return proposta


def dados_iniciais(agricultor, produtos):
    """Formulário já preenchido com o cadastro do agricultor."""

    partes_endereco = [
        agricultor.get("logradouro"), agricultor.get("numero"),
        agricultor.get("complemento"), agricultor.get("bairro"),
    ]
    dados = {
        "nome": agricultor["nome"],
        "cpf": agricultor.get("cpf") or "",
        "caf": agricultor.get("caf") or "",
        "endereco": ", ".join(p for p in partes_endereco if p),
        "telefone": agricultor.get("telefone") or "",
        "municipio": (
            f"{agricultor['municipio']}/{agricultor['uf']}" if agricultor.get("municipio") else ""
        ),
        "local_cultivo": "",
        "producao_propria": "",
        "periodo_disponivel": "",
        "local_data": "",
        "assinatura": "",
        "aceite_declaracao": False,
    }

    # Sugere a quantidade (até o que o edital pede) e o preço que ele já cadastrou
    for p in produtos:
        if p["minha_quantidade"]:
            dados[f"quantidade_{p['id_produto']}"] = str(
                min(p["minha_quantidade"], p["quantidade_solicitada"])
            )
        if p["meu_preco"]:
            dados[f"preco_{p['id_produto']}"] = str(p["meu_preco"])

    return dados


def ler_valor(texto):
    """'12,50' -> Decimal('12.50'). Devolve None se estiver vazio ou inválido."""

    texto = (texto or "").strip().replace(",", ".")
    if not texto:
        return None
    try:
        valor = Decimal(texto)
    except InvalidOperation:
        return None
    if not valor.is_finite() or valor <= 0 or valor > Decimal("99999999.99"):
        return None
    return valor.quantize(Decimal("0.01"))


def so_numeros(texto):
    return "".join(c for c in (texto or "") if c.isdigit())


def ler_proposta(edital, produtos):
    """Lê o formulário. Devolve (dados, itens, arquivos, erros)."""

    f = request.form
    erros = []

    dados = {campo: f.get(campo, "").strip() for campo in (
        "nome", "cpf", "caf", "endereco", "telefone", "municipio",
        "local_cultivo", "producao_propria", "periodo_disponivel",
        "local_data", "assinatura",
    )}
    dados["aceite_declaracao"] = f.get("aceite_declaracao") == "1"

    # 1. Identificação
    if not dados["nome"]:
        erros.append("Informe o nome completo.")
    if len(so_numeros(dados["cpf"])) != 11:
        erros.append("Informe um CPF com 11 números.")
    if edital["exige_caf"] and not dados["caf"]:
        erros.append("Este edital exige o número do CAF.")
    if not dados["endereco"]:
        erros.append("Informe o endereço.")
    if not dados["telefone"]:
        erros.append("Informe um telefone para contato.")
    if not dados["municipio"]:
        erros.append("Informe o município.")

    # 2. Produtos oferecidos
    itens = []
    preencheu_algum = False
    for p in produtos:
        id_produto = p["id_produto"]
        texto_qtd = f.get(f"quantidade_{id_produto}", "").strip()
        texto_preco = f.get(f"preco_{id_produto}", "").strip()
        dados[f"quantidade_{id_produto}"] = texto_qtd
        dados[f"preco_{id_produto}"] = texto_preco

        if not texto_qtd and not texto_preco:
            continue  # não vai oferecer este produto

        preencheu_algum = True
        quantidade = ler_valor(texto_qtd)
        preco = ler_valor(texto_preco)

        if quantidade is None or preco is None:
            erros.append(f"{p['nome']}: informe quantidade e preço unitário maiores que zero.")
            continue
        if quantidade > p["quantidade_solicitada"]:
            erros.append(
                f"{p['nome']}: o edital pede no máximo "
                f"{p['quantidade_solicitada']} {p['unidade']}."
            )
            continue
        if p["preco_maximo_kg"] and preco > p["preco_maximo_kg"]:
            erros.append(
                f"{p['nome']}: o preço máximo do edital é R$ {p['preco_maximo_kg']}."
            )
            continue

        itens.append({
            "id_produto": id_produto,
            "nome": p["nome"],
            "unidade": p["unidade"],
            "quantidade": quantidade,
            "preco_unitario": preco,
            "valor_total": (quantidade * preco).quantize(Decimal("0.01")),
        })

    if not preencheu_algum:
        erros.append("Ofereça pelo menos um produto (quantidade e preço).")

    # 3. Produção
    if not dados["local_cultivo"]:
        erros.append("Informe o local onde os produtos são cultivados.")
    if dados["producao_propria"] not in ("1", "0"):
        erros.append("Responda se os produtos são de produção própria.")
    if not dados["periodo_disponivel"]:
        erros.append("Informe o período em que os produtos estarão disponíveis.")

    # 4. Declaração
    if not dados["local_data"]:
        erros.append("Informe o local e a data.")
    if not dados["assinatura"]:
        erros.append("Digite seu nome completo no campo de assinatura.")
    if not dados["aceite_declaracao"]:
        erros.append("Marque a declaração de que as informações são verdadeiras.")

    # Tamanho dos textos (para caber no banco)
    limites = {"nome": 150, "caf": 30, "endereco": 255, "telefone": 20, "municipio": 150,
               "local_cultivo": 255, "periodo_disponivel": 255, "local_data": 150, "assinatura": 150}
    for campo, limite in limites.items():
        if len(dados[campo]) > limite:
            erros.append(f"O campo {campo.replace('_', ' ')} deve ter no máximo {limite} caracteres.")

    # Documentos
    arquivos = []
    for campo, nome, obrigatorio in DOCUMENTOS:
        enviados = [a for a in request.files.getlist(f"doc_{campo}") if a and a.filename]

        if not enviados and documento_obrigatorio(campo, obrigatorio, edital):
            erros.append(f"Envie o documento: {nome}.")

        for arquivo in enviados:
            erro = validar_arquivo(arquivo, nome)
            if erro:
                erros.append(erro)
            else:
                arquivos.append((campo, arquivo))

    return dados, itens, arquivos, erros


def salvar_proposta(edital, agricultor, dados, itens, arquivos):
    """Grava tudo. Se algo der errado, desfaz o que já foi gravado."""

    valor_total = sum(item["valor_total"] for item in itens)

    executar(
        """
        INSERT INTO propostas (
            id_edital, id_agricultor, nome, cpf, caf, endereco, telefone, municipio,
            valor_total, local_cultivo, producao_propria, periodo_disponivel,
            local_data, assinatura, aceite_declaracao
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 1)
        """,
        (
            edital["id_edital"], agricultor["id_agricultor"],
            dados["nome"], so_numeros(dados["cpf"]), dados["caf"] or None,
            dados["endereco"], dados["telefone"], dados["municipio"],
            str(valor_total), dados["local_cultivo"], int(dados["producao_propria"]),
            dados["periodo_disponivel"], dados["local_data"], dados["assinatura"],
        ),
    )

    id_proposta = consultar_um(
        "SELECT id_proposta FROM propostas WHERE id_edital = %s AND id_agricultor = %s",
        (edital["id_edital"], agricultor["id_agricultor"]),
    )["id_proposta"]

    try:
        for item in itens:
            executar(
                """
                INSERT INTO proposta_itens (id_proposta, id_produto, quantidade, preco_unitario)
                VALUES (%s, %s, %s, %s)
                """,
                (id_proposta, item["id_produto"], str(item["quantidade"]), str(item["preco_unitario"])),
            )

        for campo, arquivo in arquivos:
            salvar_documento(id_proposta, campo, arquivo)

    except Exception:
        apagar_arquivos_da_proposta(id_proposta)
        executar("DELETE FROM propostas WHERE id_proposta = %s", (id_proposta,))
        raise

    return id_proposta


def itens_da_proposta(id_proposta):
    return consultar(
        """
        SELECT
            pi.id_produto, pi.quantidade, pi.preco_unitario,
            (pi.quantidade * pi.preco_unitario) AS valor_total,
            p.nome, p.unidade_padrao AS unidade
        FROM proposta_itens pi
        INNER JOIN produtos p
            ON p.id_produto = pi.id_produto
        WHERE pi.id_proposta = %s
        ORDER BY p.nome
        """,
        (id_proposta,),
    )


def documentos_da_proposta(id_proposta):
    documentos = consultar(
        """
        SELECT id_documento, tipo, nome_original, tamanho, data_envio
        FROM proposta_documentos
        WHERE id_proposta = %s
        ORDER BY id_documento
        """,
        (id_proposta,),
    )
    for d in documentos:
        d["nome_tipo"] = NOMES_DOCUMENTOS.get(d["tipo"], d["tipo"])
    return documentos


# ---------------------------------------------------------------------
# Parte da prefeitura
# ---------------------------------------------------------------------

@bp.route("/edital/<int:id_edital>")
def listar(id_edital):
    edital = consultar_um(
        """
        SELECT e.*, p.razao_social, p.municipio, p.uf
        FROM editais e
        INNER JOIN prefeitura p
            ON p.id_prefeitura = e.id_prefeitura
        WHERE e.id_edital = %s
        """,
        (id_edital,),
    )

    if edital is None:
        flash("Edital não encontrado.", "erro")
        return redirect(url_for("editais.listar"))

    propostas = consultar(
        """
        SELECT
            pr.id_proposta, pr.nome, pr.municipio, pr.telefone, pr.valor_total,
            pr.status, pr.data_envio, pr.documentos_excluidos_em,
            (SELECT COUNT(*) FROM proposta_itens pi
              WHERE pi.id_proposta = pr.id_proposta) AS total_produtos,
            (SELECT COUNT(*) FROM proposta_documentos pd
              WHERE pd.id_proposta = pr.id_proposta) AS total_documentos
        FROM propostas pr
        WHERE pr.id_edital = %s
        ORDER BY pr.data_envio DESC
        """,
        (id_edital,),
    )

    return render_template(
        "propostas/lista.html",
        edital=edital,
        propostas=propostas,
        status_proposta=STATUS_PROPOSTA,
        data_exclusao=data_exclusao_documentos(edital),
    )


def carregar_proposta(id_proposta):
    return consultar_um(
        """
        SELECT
            pr.*,
            e.titulo AS edital_titulo, e.data_encerramento, e.exige_caf,
            pref.razao_social
        FROM propostas pr
        INNER JOIN editais e
            ON e.id_edital = pr.id_edital
        INNER JOIN prefeitura pref
            ON pref.id_prefeitura = e.id_prefeitura
        WHERE pr.id_proposta = %s
        """,
        (id_proposta,),
    )


@bp.route("/<int:id_proposta>")
def detalhe(id_proposta):
    proposta = carregar_proposta(id_proposta)

    if proposta is None:
        flash("Proposta não encontrada.", "erro")
        return redirect(url_for("editais.listar"))

    return render_template(
        "propostas/detalhe.html",
        proposta=proposta,
        itens=itens_da_proposta(id_proposta),
        documentos=documentos_da_proposta(id_proposta),
        status_proposta=STATUS_PROPOSTA,
        data_exclusao=data_exclusao_documentos(proposta),
    )


@bp.route("/<int:id_proposta>/status", methods=["POST"])
def mudar_status(id_proposta):
    status = request.form.get("status", "")
    observacao = request.form.get("observacao_prefeitura", "").strip()

    if status not in STATUS_PROPOSTA:
        flash("Escolha uma situação válida.", "erro")
    elif len(observacao) > 255:
        flash("A observação deve ter no máximo 255 caracteres.", "erro")
    else:
        linhas = executar(
            "UPDATE propostas SET status = %s, observacao_prefeitura = %s WHERE id_proposta = %s",
            (status, observacao or None, id_proposta),
        )
        if linhas:
            flash("Situação da proposta atualizada.", "ok")
        else:
            flash("Nenhuma alteração feita.", "ok")

    return redirect(url_for("propostas.detalhe", id_proposta=id_proposta))


@bp.route("/documento/<int:id_documento>")
def documento(id_documento):
    doc = consultar_um(
        "SELECT id_proposta, arquivo, nome_original FROM proposta_documentos WHERE id_documento = %s",
        (id_documento,),
    )
    if doc is None:
        abort(404)

    return send_from_directory(
        pasta_da_proposta(doc["id_proposta"]),
        doc["arquivo"],
        download_name=doc["nome_original"],
    )


@bp.route("/limpar-documentos", methods=["POST"])
def limpar_documentos():
    """Botão para a prefeitura apagar agora os documentos vencidos."""

    total = limpar_documentos_vencidos()
    flash(f"Documentos apagados de {total} proposta(s) com prazo vencido.", "ok")
    return redirect(request.referrer or url_for("editais.listar"))
