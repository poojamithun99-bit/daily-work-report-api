from flask import Blueprint, request
from auth_controller import signup, login, logout

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/auth/signup", methods=["POST"])
def signup_route():
    data = request.get_json() or {}
    return signup(data)


@auth_bp.route("/auth/login", methods=["POST"])
def login_route():
    data = request.get_json() or {}
    return login(data)


@auth_bp.route("/auth/logout", methods=["POST"])
def logout_route():
    return logout()