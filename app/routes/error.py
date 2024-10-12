from flask import render_template
import logging
import traceback

def error_404_page_not_found(e):
    logging.error('Page not found: ' + str(e))
    return render_template('error/404.html'), 404

def error_500_internal_server_error(e):
    logging.error('Internal server error: ' + str(e) + '\n' + traceback.format_exc())
    return render_template('error/500.html'), 500

def uncaught_exception(e):
    logging.error('Uncaught exception: ' + str(e) + '\n' + traceback.format_exc())
    return render_template('error/500.html'), 500