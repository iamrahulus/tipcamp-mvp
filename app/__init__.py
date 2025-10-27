from flask import Flask
from .extensions import db, migrate, login_manager, oauth
from .config import load_config
from .models import User
def create_app():
    app = Flask(__name__, template_folder='templates', static_folder='static')
    load_config(app)
    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    oauth.init_app(app)
    from .auth.routes import register_oauth
    with app.app_context():
        register_oauth(app)
    from .auth.routes import bp as auth_bp
    from .tips.routes import bp as tips_bp
    app.register_blueprint(auth_bp)
    app.register_blueprint(tips_bp)
    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))
    @app.shell_context_processor
    def make_shell_context():
        return dict(db=db, User=User)
    return app
