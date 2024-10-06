from flask import Blueprint, render_template
from flask_login import login_required

home_page = Blueprint('home_page', __name__)

@home_page.route("/home")
@login_required
def home():
    """
    Página inicial protegida que só pode ser acessada por usuários autenticados.
    """
    
    return render_template("home/home.html")
