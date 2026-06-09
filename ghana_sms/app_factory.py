from pathlib import Path

from flask import Flask
from flask_migrate import upgrade

from config import Config, ProductionConfig
from ghana_sms.extensions import db, login_manager, csrf, migrate
from ghana_sms.models import User
from ghana_sms.rate_limiter import init_rate_limiter
from ghana_sms.seed import seed_database

BASE_DIR = Path(__file__).resolve().parent.parent


def create_app(config_class=Config, init_db: bool = True) -> Flask:
    if issubclass(config_class, ProductionConfig):
        config_class.validate()

    app = Flask(
        __name__,
        template_folder=str(BASE_DIR / "templates"),
        static_folder=str(BASE_DIR / "static"),
    )
    app.config.from_object(config_class)

    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    csrf.init_app(app)
    init_rate_limiter(app.config.get("REDIS_URL") or None)

    if app.config.get("BEHIND_PROXY") or config_class.__name__ == "CloudflareConfig":
        from werkzeug.middleware.proxy_fix import ProxyFix
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1, x_prefix=1)

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))

    from ghana_sms.routes.auth import auth_bp
    from ghana_sms.routes.main import main_bp
    from ghana_sms.routes.students import students_bp
    from ghana_sms.routes.teachers import teachers_bp
    from ghana_sms.routes.academics import academics_bp
    from ghana_sms.routes.fees import fees_bp
    from ghana_sms.routes.attendance import attendance_bp
    from ghana_sms.routes.reports import reports_bp
    from ghana_sms.routes.admin import admin_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(main_bp)
    app.register_blueprint(students_bp, url_prefix="/students")
    app.register_blueprint(teachers_bp, url_prefix="/teachers")
    app.register_blueprint(academics_bp, url_prefix="/academics")
    app.register_blueprint(fees_bp, url_prefix="/fees")
    app.register_blueprint(attendance_bp, url_prefix="/attendance")
    app.register_blueprint(reports_bp, url_prefix="/reports")
    app.register_blueprint(admin_bp, url_prefix="/admin")

    @app.context_processor
    def inject_globals():
        from flask_login import current_user
        linked_children = []
        if current_user.is_authenticated and current_user.is_parent:
            linked_children = current_user.linked_students()
        return {
            "school_name": app.config["SCHOOL_NAME"],
            "school_motto": app.config["SCHOOL_MOTTO"],
            "currency": app.config["CURRENCY"],
            "show_demo_credentials": app.config.get("SHOW_DEMO_CREDENTIALS", False),
            "linked_children": linked_children,
        }

    if init_db:
        with app.app_context():
            from sqlalchemy import inspect

            if app.config.get("TESTING"):
                db.create_all()
            elif app.config.get("AUTO_MIGRATE"):
                upgrade()
            elif not inspect(db.engine).has_table("users"):
                db.create_all()

            if app.config.get("SEED_DEMO_DATA") and inspect(db.engine).has_table("users"):
                seed_database()

    return app
