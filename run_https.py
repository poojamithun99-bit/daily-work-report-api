from app import app  # Pooja's Flask app

app.config["SESSION_COOKIE_SECURE"] = True

if __name__ == "__main__":
    app.run(port=5000, ssl_context=("cert.pem", "key.pem"))