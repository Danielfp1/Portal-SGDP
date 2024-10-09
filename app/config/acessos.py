# app/decorators.py
from functools import wraps
from flask import flash, session, redirect, url_for
from flask_login import current_user

def acesso_requerido(acesso):
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            acessos = current_user.acessos

            if not acessos:
                flash("Usuário sem acessos cadastrados.", "error")
                return redirect(url_for('home_page.home'))
            
            

            if acesso not in session.get('acessos'):
                return redirect(url_for('home_page.home'))
            return f(*args, **kwargs)
        return decorated_function
    return decorator
