import os
from flask import Flask, jsonify, request
from flask_cors import CORS
from dotenv import load_dotenv

from .auth import AuthError
from .routes import properties_bp


def create_app():
    load_dotenv()

    app = Flask(__name__)

    # 🔥 pega origins do .env e limpa espaços
    origins_env = os.getenv("CORS_ORIGINS", "*")
    origins = [o.strip() for o in origins_env.split(",")]

    # 🔥 CORS bem configurado (inclui preflight)
    CORS(
        app,
        resources={r"/*": {"origins": origins}},
        supports_credentials=False,
        allow_headers=["Content-Type", "Authorization"],
        methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    )

    # 🔥 garante resposta para preflight (ANTES de qualquer auth)
    @app.before_request
    def handle_preflight():
        if request.method == "OPTIONS":
            return "", 200

    # rotas
    app.register_blueprint(properties_bp)

    # erro de auth
    @app.errorhandler(AuthError)
    def handle_auth_error(ex):
        return jsonify(ex.error), ex.status_code

    # health check
    @app.route("/health")
    def health():
        return {"status": "ok"}, 200

    return app


app = create_app()


if __name__ == "__main__":
    port = int(os.getenv("PORT", 5000))
    app.run(host="0.0.0.0", port=port)