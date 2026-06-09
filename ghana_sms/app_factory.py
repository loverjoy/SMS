from pathlib import Path

from flask import Flask

from config import Config, ProductionConfig
from ghana_sms.extensions import db, login_manager, csrf
from ghana_sms.models import User
from ghana_sms.seed import seed_database

BASE_DIR = Path(__file__).resolve().parent.parent


def create_app(config_class=Config) -> Flask:
    if config_class is ProductionConfig:
        ProductionConfig.validate()

    app = Flask(
        __name__,
        template_folder=str(BASE_DIR / "templates"),
        static_folder=str(BASE_DIR / "static"),
    )
    app.config.from_object(config_class)

    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)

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

    app.register_blueprint(auth_bp)
    app.register_blueprint(main_bp)
    app.register_blueprint(students_bp, url_prefix="/students")
    app.register_blueprint(teachers_bp, url_prefix="/teachers")
    app.register_blueprint(academics_bp, url_prefix="/academics")
    app.register_blueprint(fees_bp, url_prefix="/fees")
    app.register_blueprint(attendance_bp, url_prefix="/attendance")
    app.register_blueprint(reports_bp, url_prefix="/reports")

    @app.context_processor
    def inject_globals():
        return {
            "school_name": app.config["SCHOOL_NAME"],
            "school_motto": app.config["SCHOOL_MOTTO"],
            "currency": app.config["CURRENCY"],
            "show_demo_credentials": app.config.get("SHOW_DEMO_CREDENTIALS", False),
        }

    with app.app_context():
        db.create_all()
        if app.config.get("SEED_DEMO_DATA"):
            seed_database()

    return app
