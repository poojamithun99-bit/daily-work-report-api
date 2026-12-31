import os
from flask import Flask, jsonify
from dotenv import load_dotenv
from routes.admin import admin_bp
from routes.export import export_bp

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "dev-secret-key-change-later")
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["SESSION_COOKIE_SECURE"] = os.getenv("SESSION_COOKIE_SECURE", "false").lower() == "true"

app.register_blueprint(admin_bp)
app.register_blueprint(export_bp)


@app.route("/", methods=["GET"])
def health_check():
    return jsonify({"status": "ok", "message": "Daily Work Report API is running"}), 200


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)