
from flask import Flask, render_template

from config import SECRET_KEY

from modulos.prefeitura import bp as prefeituras_bp
from modulos.agricultores import bp as agricultores_bp
from modulos.produtos import bp as produtos_bp
from modulos.editais import bp as editais_bp
from modulos.compatibilidade import bp as compatibilidade_bp
from modulos.edital_produtos import bp as edital_produtos_bp
from modulos.area_agricultor import bp as area_agricultor_bp


app = Flask(__name__)
app.secret_key = SECRET_KEY

# Registro dos módulos do sistema
app.register_blueprint(prefeituras_bp)
app.register_blueprint(agricultores_bp)
app.register_blueprint(produtos_bp)
app.register_blueprint(editais_bp)
app.register_blueprint(compatibilidade_bp)
app.register_blueprint(edital_produtos_bp)
app.register_blueprint(area_agricultor_bp)


@app.route("/")
def inicio():
    return render_template("inicio.html")

@app.route("/administrador")
def administrador():
    """Página inicial da Área do Administrador."""
    return render_template("administrador/inicio.html")

if __name__ == "__main__":
    app.run(debug=True)
