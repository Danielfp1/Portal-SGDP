# app/decorators.py
from functools import wraps
from flask import session, redirect, url_for

def acesso_requerido(acesso):
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if acesso not in session.get('acessos'):
                return redirect(url_for('no_access'))
            return f(*args, **kwargs)
        return decorated_function
    return decorator
