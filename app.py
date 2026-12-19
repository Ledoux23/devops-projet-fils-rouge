from flask import Flask, render_template
import socket
import os

app = Flask(__name__)

# URLs des applications récupérées depuis les variables d'environnement
ODOO_URL = os.environ.get("ODOO_URL", "#")
PGADMIN_URL = os.environ.get("PGADMIN_URL", "#")


@app.route("/")
def main():
    return render_template(
        "index.html",
        name=socket.gethostname(),
        odoo_url=ODOO_URL,
        pgadmin_url=PGADMIN_URL
    )


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080)