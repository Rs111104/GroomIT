"""GroomIt360 — Flask application factory."""
import logging
import os

from flask import Flask, render_template, session, redirect, url_for
from flask_wtf.csrf import CSRFProtect

from config import config as AppConfig
import db as database
from blueprints.auth import auth_bp
from blueprints.dashboard import dashboard_bp
from blueprints.booking import booking_bp
from blueprints.api import api_bp

csrf = CSRFProtect()


def create_app():
    app = Flask(__name__)
    app.config.from_object(AppConfig)
    csrf.init_app(app)

    logging.basicConfig(level=logging.INFO)

    app.teardown_appcontext(database.close_db)

    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(booking_bp)
    app.register_blueprint(api_bp)

    from flask import Blueprint
    main_bp = Blueprint('main', __name__)

    @main_bp.route('/')
    def landing():
        return render_template('landing.html')

    app.register_blueprint(main_bp)

    @app.context_processor
    def inject_globals():
        branches = []
        unread = 0
        if session.get('user_id') and session.get('branch_id'):
            with app.app_context():
                branches = database.get_branches()
                unread = database.count_unread_notifications(
                    session['user_id'], session['branch_id'],
                )
        return dict(
            app_name=app.config['APP_NAME'],
            branches=branches,
            unread_notifications=unread,
            whatsapp_url=app.config['WHATSAPP_DEMO_URL'],
        )

    @app.errorhandler(404)
    def not_found(e):
        return render_template('errors/404.html'), 404

    @app.errorhandler(403)
    def forbidden(e):
        return render_template('errors/403.html'), 403

    @app.errorhandler(500)
    def server_error(e):
        app.logger.error('Server error: %s', e)
        return render_template('errors/500.html'), 500

    database.init_db(app)
    return app


app = create_app()

if __name__ == '__main__':
    port = int(os.getenv('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=app.config['DEBUG'])
