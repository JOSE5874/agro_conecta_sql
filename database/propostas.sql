-- =====================================================================
-- Agro Conecta - Propostas dos agricultores para os editais
--
-- Rode este arquivo UMA vez no banco que já existe
-- (não apaga nada, só cria as 3 tabelas novas).
-- =====================================================================

USE agro_conecta_sistema;


-- Proposta de venda: uma por agricultor em cada edital

CREATE TABLE IF NOT EXISTS propostas (
    id_proposta INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
    id_edital INT NOT NULL,
    id_agricultor INT NOT NULL,

    -- 1. Identificação do agricultor (cópia do que ele enviou)
    nome VARCHAR(150) NOT NULL,
    cpf CHAR(11) NOT NULL,
    caf VARCHAR(30),
    endereco VARCHAR(255) NOT NULL,
    telefone VARCHAR(20) NOT NULL,
    municipio VARCHAR(150) NOT NULL,

    -- 2. Valor total dos produtos oferecidos
    valor_total DECIMAL(12,2) NOT NULL,

    -- 3. Informações sobre a produção
    local_cultivo VARCHAR(255) NOT NULL,
    producao_propria BOOLEAN NOT NULL,
    periodo_disponivel VARCHAR(255) NOT NULL,

    -- 4. Declaração do agricultor
    local_data VARCHAR(150) NOT NULL,
    assinatura VARCHAR(150) NOT NULL,
    aceite_declaracao BOOLEAN NOT NULL,

    -- Análise da prefeitura
    status ENUM(
        'enviada',
        'em_analise',
        'aprovada',
        'reprovada'
    ) NOT NULL DEFAULT 'enviada',
    observacao_prefeitura VARCHAR(255),

    data_envio TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    data_atualizacao TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP,

    -- Preenchida quando os arquivos dos documentos são apagados
    documentos_excluidos_em DATETIME NULL,

    UNIQUE (id_edital, id_agricultor),

    CONSTRAINT fk_propostas_edital
        FOREIGN KEY (id_edital)
        REFERENCES editais(id_edital),

    CONSTRAINT fk_propostas_agricultor
        FOREIGN KEY (id_agricultor)
        REFERENCES agricultores(id_agricultor),

    CHECK (valor_total >= 0),
    CHECK (aceite_declaracao = 1)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;


-- Produtos oferecidos na proposta

CREATE TABLE IF NOT EXISTS proposta_itens (
    id_proposta INT NOT NULL,
    id_produto INT NOT NULL,
    quantidade DECIMAL(10,2) NOT NULL,
    preco_unitario DECIMAL(10,2) NOT NULL,

    PRIMARY KEY (id_proposta, id_produto),

    CONSTRAINT fk_proposta_itens_proposta
        FOREIGN KEY (id_proposta)
        REFERENCES propostas(id_proposta)
        ON DELETE CASCADE,

    CONSTRAINT fk_proposta_itens_produto
        FOREIGN KEY (id_produto)
        REFERENCES produtos(id_produto),

    CHECK (quantidade > 0),
    CHECK (preco_unitario > 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;


-- Arquivos dos documentos (o arquivo fica na pasta uploads/,
-- aqui fica só o nome dele)

CREATE TABLE IF NOT EXISTS proposta_documentos (
    id_documento INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
    id_proposta INT NOT NULL,
    tipo VARCHAR(40) NOT NULL,
    nome_original VARCHAR(255) NOT NULL,
    arquivo VARCHAR(255) NOT NULL,
    tamanho INT NOT NULL,
    data_envio TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_proposta_documentos_proposta
        FOREIGN KEY (id_proposta)
        REFERENCES propostas(id_proposta)
        ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
