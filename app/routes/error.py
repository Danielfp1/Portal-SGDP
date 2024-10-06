from flask import render_template

def error_404_page_not_found(e):
    return render_template('error/404.html'), 404

def error_500_internal_server_error(e):
    return render_template('error/500.html'), 500