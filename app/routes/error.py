from flask import render_template
import logging
import traceback

from app.config.db import db

def error_404_page_not_found(e):
    logging.error('Page not found: ' + str(e))
    return render_template('error/404.html'), 404


def uncaught_exception(e):
    db.session.rollback()
    logging.error('Uncaught exception: ' + str(e) + '\n' + traceback.format_exc())
    return render_template('error/500.html'), 500