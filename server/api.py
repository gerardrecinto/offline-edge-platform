import os

from flask import Flask, jsonify, request, send_from_directory

import assist
import store


def create_app():
    app = Flask(__name__, static_folder=None)
    static = os.environ.get("STATIC", "/app/web")

    def query(sql):
        with store.connect() as db:
            return jsonify(db.execute(sql).fetchall())

    @app.get("/healthz")
    def healthz():
        with store.connect() as db:
            db.execute("SELECT 1")
        return {"ok": True}

    @app.get("/api/devices")
    def devices():
        return query("""SELECT device_id, count(*) AS readings, max(seq) AS last_seq, max(at) AS last_seen,
            (array_agg(temp_c ORDER BY seq DESC))[1] AS temp_c, (array_agg(volts ORDER BY seq DESC))[1] AS volts
            FROM readings GROUP BY device_id ORDER BY device_id""")

    @app.get("/api/alerts")
    def alerts():
        return query("SELECT * FROM alerts ORDER BY created DESC LIMIT 50")

    @app.post("/api/assist")
    def ask():
        question = (request.get_json(silent=True) or {}).get("question", "")
        if not isinstance(question, str) or not 0 < len(question) <= 500:
            return {"error": "question must be 1 to 500 characters"}, 400
        return assist.answer(question)

    @app.get("/")
    @app.get("/<path:name>")
    def web(name="index.html"):
        return send_from_directory(static, name)

    return app


if __name__ == "__main__":
    from waitress import serve
    store.init()
    serve(create_app(), host="0.0.0.0", port=8097)
