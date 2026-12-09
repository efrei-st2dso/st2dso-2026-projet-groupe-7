"""GitHub device OAuth, then short-lived opaque Portelune sessions.

Only GitHub's verified numeric user ID grants access. GitHub access/refresh tokens
never reach the browser or durable storage. The production identity reads private
challenge/session blobs; only hashes of Portelune bearer tokens are stored.
"""

import hashlib
import json
import math
import re
import secrets
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import HTTPRedirectHandler, Request, build_opener

import jwt

from portelune.storage import Conflict

EMPLOYEE_IDS = {104194626, 124362575, 134039655}
SESSION_TTL = 3600
TOKEN = re.compile(r"[A-Za-z0-9_-]{43}")


class AuthFailure(Exception):
    def __init__(self, status, code, retry_after=0):
        self.status, self.code, self.retry_after = status, code, retry_after


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class GitHubProvider:
    def __init__(self, client_id):
        if not re.fullmatch(r"[A-Za-z0-9_.-]{10,100}", client_id):
            raise ValueError("Invalid GitHub OAuth client ID")
        self.client_id = client_id
        self.http = build_opener(NoRedirect())

    def request(self, url, data=None, token=None):
        if url not in {
            "https://github.com/login/device/code",
            "https://github.com/login/oauth/access_token",
            "https://api.github.com/user",
        }:
            raise ValueError("Only the fixed GitHub OAuth endpoints are allowed")
        headers = {"Accept": "application/json", "User-Agent": "Portelune-groupe-7"}
        if token:
            headers["Authorization"] = f"Bearer {token}"
            headers["Accept"] = "application/vnd.github+json"
        body = urlencode(data).encode() if data is not None else None
        request = Request(url, data=body, headers=headers)  # noqa: S310 - exact HTTPS allowlist above
        try:
            with self.http.open(request, timeout=10) as response:
                result = json.loads(response.read(65536))
                if not isinstance(result, dict):
                    raise ValueError
                return result
        except (HTTPError, URLError, TimeoutError, ValueError, OSError):
            raise AuthFailure(503, "github_unavailable", 10) from None

    def start(self):
        return self.request(
            "https://github.com/login/device/code",
            {"client_id": self.client_id, "scope": ""},
        )

    def poll(self, device_code):
        return self.request(
            "https://github.com/login/oauth/access_token",
            {
                "client_id": self.client_id,
                "device_code": device_code,
                "grant_type": "urn:ietf:params:oauth:grant-type:device_code",
            },
        )

    def user(self, token):
        return self.request("https://api.github.com/user", token=token)


class GitHubSessions:
    def __init__(self, store, provider, allowed_agents, clock=time.time):
        self.store, self.provider, self.clock = store, provider, clock
        self.agents = {int(agent) for agent in allowed_agents}
        if len(self.agents) < 2 or not self.agents <= EMPLOYEE_IDS:
            raise ValueError("Only the approved employee GitHub IDs can be agents")

    @staticmethod
    def key(kind, token):
        if not isinstance(token, str) or not TOKEN.fullmatch(token):
            raise AuthFailure(401, "invalid_session")
        return f"auth/{kind}/{hashlib.sha256(token.encode()).hexdigest()}.json"

    def load(self, key):
        raw, version = self.store.get(key)
        return json.loads(raw), version

    def save(self, key, value, version=None):
        self.store.put(key, json.dumps(value).encode(), version)

    def limit_starts(self):
        key = f"auth/limits/start-{int(self.clock() // 600)}.json"
        for _ in range(3):
            try:
                value, version = self.load(key)
            except KeyError:
                value, version = (
                    {"expires_at": (int(self.clock() // 600) + 1) * 600, "count": 0},
                    None,
                )
            if value["expires_at"] <= self.clock():
                value = {"expires_at": (int(self.clock() // 600) + 1) * 600, "count": 0}
            if value["count"] >= 30:
                raise AuthFailure(429, "login_rate_limited", 60)
            value["count"] += 1
            try:
                self.save(key, value, version)
                return
            except Conflict:
                continue
        raise AuthFailure(429, "login_busy", 5)

    def start(self):
        self.limit_starts()
        data = self.provider.start()
        if (
            data.get("verification_uri") != "https://github.com/login/device"
            or not re.fullmatch(r"[A-Z0-9]{4}-[A-Z0-9]{4}", data.get("user_code", ""))
            or not isinstance(data.get("device_code"), str)
            or not 1 <= len(data["device_code"]) <= 4096
            or not isinstance(data.get("expires_in"), int)
            or not 1 <= data["expires_in"] <= 1800
        ):
            raise AuthFailure(503, "invalid_provider_response")
        challenge = secrets.token_urlsafe(32)
        interval = max(5, min(int(data.get("interval", 5)), 60))
        expires_at = self.clock() + data["expires_in"]
        self.save(
            self.key("challenges", challenge),
            {
                "device_code": data["device_code"],
                "expires_at": expires_at,
                "interval": interval,
                "next_poll": self.clock() + interval,
            },
        )
        return {
            "challenge": challenge,
            "user_code": data["user_code"],
            "verification_uri": data["verification_uri"],
            "expires_in": data["expires_in"],
            "interval": interval,
        }

    def poll(self, challenge):
        key = self.key("challenges", challenge)
        try:
            value, version = self.load(key)
        except KeyError:
            raise AuthFailure(401, "login_expired") from None
        now = self.clock()
        if value["expires_at"] <= now:
            self.store.delete(key)
            raise AuthFailure(401, "login_expired")
        if value["next_poll"] > now:
            raise AuthFailure(429, "poll_too_fast", math.ceil(value["next_poll"] - now))
        # Optimistic lease: one provider request, even with multiple replicas/workers.
        value["next_poll"] = now + 45
        self.save(key, value, version)
        _, lease = self.load(key)
        try:
            data = self.provider.poll(value["device_code"])
        except AuthFailure:
            value["next_poll"] = self.clock() + value["interval"]
            self.save(key, value, lease)
            raise
        error = data.get("error")
        if error in {"authorization_pending", "slow_down"}:
            if error == "slow_down":
                value["interval"] += 5
            value["next_poll"] = self.clock() + value["interval"]
            self.save(key, value, lease)
            return {"status": "pending", "interval": value["interval"]}
        if error or not isinstance(data.get("access_token"), str):
            self.store.delete(key)
            raise AuthFailure(401, "login_refused")
        # This dedicated app needs no repository, email, organization or profile scope.
        if data.get("scope", "").strip() or data.get("token_type", "").lower() != "bearer":
            self.store.delete(key)
            raise AuthFailure(403, "unexpected_oauth_permissions")
        try:
            user = self.provider.user(data["access_token"])
        finally:
            # Never keep GitHub credentials or refresh tokens after the exchange.
            self.store.delete(key)
        agent = user.get("id")
        if type(agent) is not int or agent not in self.agents or user.get("type") != "User":
            raise AuthFailure(403, "agent_not_allowed")
        token = secrets.token_urlsafe(32)
        expires_at = self.clock() + SESSION_TTL
        self.save(
            self.key("sessions", token),
            {"agent": f"github:{agent}", "expires_at": expires_at},
        )
        return {"status": "connected", "session": token, "expires_at": expires_at}

    def __call__(self, token):
        try:
            key = self.key("sessions", token)
            value, _ = self.load(key)
        except (AuthFailure, KeyError):
            raise jwt.InvalidTokenError("Session invalid") from None
        if value["expires_at"] <= self.clock():
            self.store.delete(key)
            raise jwt.InvalidTokenError("Session expired")
        if value["agent"] not in {f"github:{agent}" for agent in self.agents}:
            raise jwt.InvalidTokenError("Agent no longer allowed")
        return value["agent"]

    def revoke(self, token):
        self.store.delete(self.key("sessions", token))
