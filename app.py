
import os
from flask import Flask, jsonify
from dotenv import load_dotenv

from routes.admin import admin_bp

from routes.employee import employee_bp
from routes.export import export_bp
from routes.auth import auth_bp

 

load_dotenv()

app = Flask(__name__)
<<<<<<< HEAD
from routes.reports import reports_bp
app.register_blueprint(reports_bp)
=======
>>>>>>> origin/feat/auth

app.secret_key = os.getenv("SECRET_KEY", "dev-secret-key-change-later")

# Register all routes
app.register_blueprint(admin_bp)
app.register_blueprint(export_bp)
<<<<<<< HEAD
app.register_blueprint(employee_bp)
=======
app.register_blueprint(auth_bp)

>>>>>>> origin/feat/auth

@app.route("/", methods=["GET"])
def health_check():
    return jsonify({
        "status": "ok",
        "message": "Daily Work Report API is running"
    }), 200


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)