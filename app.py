
from flask import Flask, render_template, flash, redirect, request

from config import SECRET_KEY, TAMANHO_MAXIMO_ENVIO_MB

from modulos.prefeitura import bp as prefeituras_bp
from modulos.agricultores import bp as agricultores_bp
from modulos.produtos import bp as produtos_bp
from modulos.editais import bp as editais_bp
from modulos.compatibilidade import bp as compatibilidade_bp
from modulos.edital_produtos import bp as edital_produtos_bp
from modulos.area_agricultor import bp as area_agricultor_bp
from modulos.propostas import bp as propostas_bp
from servicos.documentos import limpar_se_precisar


app = Flask(__name__)
app.secret_key = SECRET_KEY

# Limite de tamanho de cada envio (soma de todos os documentos da proposta)
app.config["MAX_CONTENT_LENGTH"] = TAMANHO_MAXIMO_ENVIO_MB * 1024 * 1024

# Registro dos módulos do sistema
app.register_blueprint(prefeituras_bp)
app.register_blueprint(agricultores_bp)
app.register_blueprint(produtos_bp)
app.register_blueprint(editais_bp)
app.register_blueprint(compatibilidade_bp)
app.register_blueprint(edital_produtos_bp)
app.register_blueprint(area_agricultor_bp)
app.register_blueprint(propostas_bp)


@app.before_request
def limpar_documentos_antigos():
    """Apaga os documentos vencidos (roda no máximo 1 vez por hora)."""
    limpar_se_precisar()


@app.errorhandler(413)
def envio_grande_demais(erro):
    flash(
        f"Os arquivos enviados passam de {TAMANHO_MAXIMO_ENVIO_MB} MB no total. "
        "Envie arquivos menores (fotos em tamanho menor ou PDF).",
        "erro",
    )
    return redirect(request.referrer or "/")


@app.route("/")
def inicio():
    return render_template("inicio.html")

@app.route("/administrador")
def administrador():
    """Página inicial da Área do Administrador."""
    return render_template("administrador/inicio.html")

if __name__ == "__main__":
    app.run(debug=True)
