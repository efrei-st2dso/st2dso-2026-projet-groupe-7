import hashlib
import hmac
import io
import json
import logging
import os
import secrets
import time
import uuid
from functools import wraps

import jwt
from flask import Flask, abort, g, jsonify, redirect, render_template, request, send_file
from werkzeug.exceptions import HTTPException

from portelune.auth import AuthFailure, GitHubProvider, GitHubSessions
from portelune.storage import BlobStore, Conflict, load_case, save_case

MAX_FILES = 10
MAX_BYTES = 5 * 1024 * 1024
RETENTION = 30 * 86400
audit_logger = logging.getLogger("portelune.audit")


def audit(event):
    # No request URL, filename, token, identity or document body in logs.
    audit_logger.warning(json.dumps({"event": event, "time": int(time.time())}))


def create_app(config=None, store=None, verifier=None, clock=time.time, oauth=None):
    app = Flask(__name__)
    app.config.update(
        MAX_CONTENT_LENGTH=MAX_BYTES + 65536,
        TESTING=False,
        PRODUCTION=os.getenv("PORTELUNE_ENV") == "production",
    )
    if config:
        app.config.update(config)
    if app.config["PRODUCTION"]:
        if app.config["TESTING"]:
            raise RuntimeError("Testing forbidden in production")
        if not all(
            os.getenv(k)
            for k in [
                "STORAGE_ACCOUNT_URL",
                "MANAGED_IDENTITY_CLIENT_ID",
                "GITHUB_OAUTH_CLIENT_ID",
                "GITHUB_AGENT_IDS",
                "PUBLIC_ORIGIN",
            ]
        ):
            raise RuntimeError("Production identity/storage configuration incomplete")
        store = BlobStore(
            os.environ["STORAGE_ACCOUNT_URL"], os.environ["MANAGED_IDENTITY_CLIENT_ID"]
        )
        app.config["PUBLIC_ORIGIN"] = os.environ["PUBLIC_ORIGIN"]
        if app.config["PUBLIC_ORIGIN"] != (
            "https://projet-g7-portelune."
            "wonderfulcliff-67725120.francecentral.azurecontainerapps.io"
        ):
            raise RuntimeError("Unexpected production origin")
        oauth = GitHubSessions(
            store,
            GitHubProvider(os.environ["GITHUB_OAUTH_CLIENT_ID"]),
            json.loads(os.environ["GITHUB_AGENT_IDS"]),
            clock,
        )
        verifier = oauth
    elif not app.config["TESTING"]:
        raise RuntimeError("Use tests or configure production; no development auth bypass")
    app.extensions["store"] = store
    app.extensions["oauth"] = oauth

    def agent_required(fn):
        @wraps(fn)
        def guarded(*args, **kwargs):
            auth = request.headers.get("Authorization", "")
            if not auth.startswith("Bearer ") or verifier is None:
                audit("auth_denied")
                abort(401)
            try:
                g.agent = verifier(auth[7:])
            except (jwt.PyJWTError, ValueError):
                audit("auth_denied")
                abort(401)
            return fn(*args, **kwargs)

        return guarded

    def case_by_id(case_id):
        try:
            uuid.UUID(case_id)
            case, version = load_case(store, case_id)
        except (KeyError, ValueError):
            abort(404)
        if case["delete_at"] is not None and clock() >= case["delete_at"]:
            abort(404)
        return case, version

    def owned_case(case_id):
        case, version = case_by_id(case_id)
        if case["owner"] != g.agent:
            audit("ownership_denied")
            abort(404)
        return case, version

    @app.after_request
    def headers(response):
        response.headers.update(
            {
                "Cache-Control": "no-store",
                "X-Content-Type-Options": "nosniff",
                "Referrer-Policy": "no-referrer",
                "X-Frame-Options": "DENY",
                "Content-Security-Policy": "default-src 'self'; frame-ancestors 'none'; "
                "base-uri 'none'; form-action 'self'; connect-src 'self'; frame-src 'none'",
                "Strict-Transport-Security": "max-age=31536000",
            }
        )
        return response

    @app.errorhandler(HTTPException)
    def http_error(error):
        return jsonify(error=error.name), error.code

    @app.errorhandler(Conflict)
    def concurrent_update(_error):
        return jsonify(error="Concurrent change; retry"), 409

    @app.get("/")
    def index():
        return render_template("index.html", synthetic=app.config["TESTING"] and oauth is None)

    @app.get("/auth/config")
    def auth_config():
        if oauth is None:
            return jsonify(mode="synthetic-local")
        return jsonify(mode="github-oauth", session_seconds=3600)

    def oauth_request():
        if oauth is None:
            abort(503)
        if (
            request.headers.get("Origin") != app.config.get("PUBLIC_ORIGIN")
            or request.headers.get("X-Portelune-Request") != "1"
            or request.headers.get("Sec-Fetch-Site", "same-origin") != "same-origin"
            or not request.is_json
        ):
            abort(403)

    @app.errorhandler(AuthFailure)
    def oauth_error(error):
        audit("oauth_denied")
        response = jsonify(error=error.code)
        if error.retry_after:
            response.headers["Retry-After"] = str(error.retry_after)
        return response, error.status

    @app.post("/auth/device")
    def start_oauth():
        oauth_request()
        return jsonify(oauth.start()), 201

    @app.post("/auth/device/poll")
    def poll_oauth():
        oauth_request()
        body = request.get_json(silent=True)
        if not isinstance(body, dict):
            abort(400)
        return jsonify(oauth.poll(body.get("challenge")))

    @app.post("/auth/logout")
    def logout_oauth():
        oauth_request()
        auth = request.headers.get("Authorization", "")
        if not auth.startswith("Bearer "):
            abort(401)
        oauth.revoke(auth[7:])
        return "", 204

    @app.get("/auth/callback")
    def unused_web_callback():
        # Registration requires a URI; device OAuth exchanges only private POST bodies.
        return redirect("/", code=303)

    @app.get("/openapi.json")
    def api_schema():
        return app.send_static_file("openapi.json")

    @app.get("/deposit/<uuid:case_id>")
    def deposit_page(case_id):
        return render_template("deposit.html", case_id=str(case_id))

    @app.get("/healthz")
    def health():
        return jsonify(status="ok")

    @app.get("/version")
    def version():
        return jsonify(
            commit=os.getenv("BUILD_COMMIT", "unbuilt"),
            pipeline=os.getenv("BUILD_RUN_URL", "unbuilt"),
        )

    @app.post("/api/cases")
    @agent_required
    def create_case():
        token = secrets.token_urlsafe(32)
        now = clock()
        case = {
            "id": str(uuid.uuid4()),
            "owner": g.agent,
            "created_at": now,
            "token_hash": hashlib.sha256(token.encode()).hexdigest(),
            "upload_until": now + 7 * 86400,
            "decision": None,
            "delete_at": None,
            "files": [],
        }
        save_case(store, case)
        audit("case_created")
        return jsonify(id=case["id"], deposit_path=f"/deposit/{case['id']}#{token}"), 201

    @app.get("/api/cases")
    @agent_required
    def list_cases():
        cases = []
        for key in store.keys("metadata/"):
            try:
                case, _ = load_case(store, key.removeprefix("metadata/").removesuffix(".json"))
            except KeyError:
                continue
            if case["owner"] == g.agent and (
                case["delete_at"] is None or clock() < case["delete_at"]
            ):
                cases.append({k: case[k] for k in ["id", "decision", "delete_at", "files"]})
        return jsonify(cases)

    @app.post("/api/deposits/<case_id>")
    def upload(case_id):
        case, version = case_by_id(case_id)
        token = request.headers.get("X-Deposit-Token", "")
        if not hmac.compare_digest(hashlib.sha256(token.encode()).hexdigest(), case["token_hash"]):
            audit("deposit_denied")
            abort(403)
        if case["decision"] is not None or clock() >= case["upload_until"]:
            audit("deposit_denied")
            abort(410)
        if len(case["files"]) >= MAX_FILES:
            abort(409)
        file = request.files.get("document")
        if not file:
            abort(400)
        body = file.read(MAX_BYTES + 1)
        if len(body) > MAX_BYTES:
            abort(413)
        types = [
            (b"%PDF-", "application/pdf", "pdf"),
            (b"\x89PNG\r\n\x1a\n", "image/png", "png"),
            (b"\xff\xd8\xff", "image/jpeg", "jpg"),
        ]
        kind = next((t for t in types if body.startswith(t[0])), None)
        if kind is None:
            audit("upload_rejected")
            abort(415)
        file_id = str(uuid.uuid4())
        key = f"documents/{case_id}/{file_id}"
        store.put(key, body)
        case["files"].append({"id": file_id, "type": kind[1], "extension": kind[2]})
        try:
            save_case(store, case, version)
        except Conflict:
            store.delete(key)
            raise
        audit("upload_accepted")
        return jsonify(id=file_id), 201

    @app.get("/api/cases/<case_id>/documents/<file_id>")
    @agent_required
    def download(case_id, file_id):
        case, _ = owned_case(case_id)
        document = next((f for f in case["files"] if f["id"] == file_id), None)
        if document is None:
            abort(404)
        try:
            body, _ = store.get(f"documents/{case_id}/{file_id}")
        except KeyError:
            abort(404)
        audit("document_read")
        return send_file(
            io.BytesIO(body),
            mimetype="application/octet-stream",
            as_attachment=True,
            download_name=f"document.{document['extension']}",
        )

    @app.post("/api/cases/<case_id>/decision")
    @agent_required
    def decide(case_id):
        case, version = owned_case(case_id)
        value = (request.get_json(silent=True) or {}).get("decision")
        if value not in {"retained", "rejected"}:
            abort(400)
        if case["decision"] is not None:
            abort(409)
        case.update(decision=value, delete_at=clock() + RETENTION)
        save_case(store, case, version)
        audit("case_decided")
        return jsonify(decision=value, delete_at=case["delete_at"])

    return app
