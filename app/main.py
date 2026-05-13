import os
from flask import Flask, jsonify
from flask_cors import CORS
from dotenv import load_dotenv

from .auth import AuthError
from .routes import properties_bp


def create_app():
    load_dotenv()
    app = Flask(__name__)

    origins = [o.strip() for o in os.getenv("CORS_ORIGINS", "*").split(",")]
    CORS(app, resources={r"/*": {"origins": origins}}, supports_credentials=False)

    app.register_blueprint(properties_bp)

    @app.errorhandler(AuthError)
    def handle_auth_error(ex):
        return jsonify(ex.error), ex.status_code

    @app.route("/health")
    def health():
        return {"status": "ok"}, 200

    return app


app = create_app()


if __name__ == "__main__":
    port = int(os.getenv("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
