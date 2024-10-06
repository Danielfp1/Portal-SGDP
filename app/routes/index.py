from flask import Blueprint, redirect, url_for

index_page = Blueprint('index_page', __name__)

@index_page.route("/")
def main():
    """
    Renderiza a página principal.
    """
    
    return redirect(url_for('login_page.login'))
