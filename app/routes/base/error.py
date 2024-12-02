# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import logging
import traceback

# Imports de terceiros
from flask import render_template

# Imports locais
from app.config.db import db

# =================================================================================================================================================================
# Flask error handlers
# =================================================================================================================================================================

def error_404_page_not_found(e):
    logging.error('Page not found: ' + str(e) + '\n' + traceback.format_exc())
    return render_template('base/error/404.html'), 404


def uncaught_exception(e):
    db.session.rollback()
    logging.error('Uncaught exception: ' + str(e) + '\n' + traceback.format_exc())
    return render_template('base/error/500.html'), 500