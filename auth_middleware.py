from flask import session, jsonify


def require_auth():
    if "user_id" not in session:
        return jsonify({
            "error": "Unauthorized: please log in"
        }), 401

    return None


def require_admin():
    auth_error = require_auth()

    if auth_error:
        return auth_error

    if session.get("role") != "admin":
        return jsonify({
            "error": "Forbidden: admin access only"
        }), 403

    return None