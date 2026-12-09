"""Inspect or configure only the Portelune registration; never create credentials.

Uses the current Azure CLI identity. No token, password or user email is printed.
Azure resource mutations still run exclusively through protected GitHub jobs.
"""

import argparse
import json
import shutil
import subprocess
import uuid
from urllib.error import HTTPError
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen

TENANT = "efdc1851-e945-4f92-a9a6-7877500e80a9"
NAME = "projet-g7-portelune"
SCOPE_ID = str(uuid.uuid5(uuid.NAMESPACE_URL, f"{TENANT}/{NAME}/access_as_agent"))


def az_json(*args):
    result = subprocess.run(  # noqa: S603 - fixed CLI commands, no shell or request input
        [shutil.which("az") or "/usr/bin/az", *args, "--only-show-errors", "-o", "json"],
        capture_output=True,
        text=True,
        check=False,
        timeout=60,
    )
    if result.returncode:
        raise RuntimeError("Azure identity unavailable; complete Microsoft sign-in")
    return json.loads(result.stdout)


class Directory:
    def __init__(self):
        session = az_json("account", "show")
        if session["tenantId"] != TENANT:
            raise RuntimeError("Wrong directory: use the project's tenant")
        self.token = az_json(
            "account", "get-access-token", "--resource", "https://graph.microsoft.com/"
        )["accessToken"]

    def call(self, path, method="GET", body=None):
        request = Request(
            "https://graph.microsoft.com/v1.0/" + path,
            data=json.dumps(body).encode() if body is not None else None,
            headers={"Authorization": f"Bearer {self.token}", "Content-Type": "application/json"},
            method=method,
        )
        try:
            with urlopen(request, timeout=30) as response:  # noqa: S310 - fixed Microsoft origin
                raw = response.read()
                return json.loads(raw) if raw else {}
        except HTTPError as error:
            # Graph's response may include private identifiers: expose status only.
            raise RuntimeError(f"Microsoft Graph refused {method} (HTTP {error.code})") from None


def callback(value):
    parts = urlsplit(value)
    local = parts.scheme == "http" and parts.netloc == "localhost:8000"
    azure = (
        parts.scheme == "https"
        and parts.hostname is not None
        and parts.hostname.startswith("projet-g7-portelune.")
        and parts.hostname.endswith(".azurecontainerapps.io")
        and parts.netloc == parts.hostname
    )
    if not (local or azure) or parts.path != "/auth/callback" or parts.query or parts.fragment:
        raise argparse.ArgumentTypeError(
            "Only the project HTTPS callback or localhost:8000 is allowed"
        )
    return value


def desired_api(client_id):
    return {
        "requestedAccessTokenVersion": 2,
        "oauth2PermissionScopes": [
            {
                "id": SCOPE_ID,
                "value": "access_as_agent",
                "type": "User",
                "isEnabled": True,
                "adminConsentDisplayName": "Access Portelune as an agent",
                "adminConsentDescription": "Access only cases allowed by Portelune's agent policy.",
                "userConsentDisplayName": "Access Portelune as an agent",
                "userConsentDescription": "Create and manage your own Portelune cases.",
            }
        ],
        "preAuthorizedApplications": [{"appId": client_id, "delegatedPermissionIds": [SCOPE_ID]}],
    }


def inspect(directory):
    query = urlencode({"$filter": f"displayName eq '{NAME}'", "$select": "id,appId,displayName"})
    apps = directory.call("applications?" + query)["value"]
    if len(apps) > 1:
        raise RuntimeError(
            "Multiple registrations: select the existing project registration manually"
        )
    return apps[0] if apps else None


def configure(directory, redirects):
    app = inspect(directory)
    if app is None:
        app = directory.call(
            "applications", "POST", {"displayName": NAME, "signInAudience": "AzureADMyOrg"}
        )
    existing = directory.call(
        f"applications/{app['id']}?"
        + urlencode({"$select": "spa,api,passwordCredentials,keyCredentials"})
    )
    if existing.get("passwordCredentials") or existing.get("keyCredentials"):
        raise RuntimeError("Existing credentials require review; no credential is modified")
    preauthorized = existing.get("api", {}).get("preAuthorizedApplications", [])
    if any(item.get("appId") != app["appId"] for item in preauthorized):
        raise RuntimeError("Existing API clients require review; no client is overwritten")
    scopes = existing.get("api", {}).get("oauth2PermissionScopes", [])
    if any(scope.get("id") != SCOPE_ID for scope in scopes):
        raise RuntimeError("Existing API scopes require review; no existing scope is overwritten")
    old_redirects = existing.get("spa", {}).get("redirectUris", [])
    if any(uri not in redirects for uri in old_redirects):
        raise RuntimeError("Existing redirect URI differs: review before replacing it")
    body = {
        "identifierUris": [f"api://{app['appId']}"],
        "signInAudience": "AzureADMyOrg",
        "api": desired_api(app["appId"]),
        "spa": {"redirectUris": redirects},
        "web": {
            "implicitGrantSettings": {
                "enableAccessTokenIssuance": False,
                "enableIdTokenIssuance": False,
            }
        },
    }
    directory.call(f"applications/{app['id']}", "PATCH", body)
    query = urlencode({"$filter": f"appId eq '{app['appId']}'", "$select": "id"})
    principals = directory.call("servicePrincipals?" + query)["value"]
    if not principals:
        directory.call("servicePrincipals", "POST", {"appId": app["appId"]})
    result = directory.call(f"applications/{app['id']}?$select=appId,spa,api,identifierUris")
    if result["api"]["requestedAccessTokenVersion"] != 2 or set(
        result["spa"]["redirectUris"]
    ) != set(redirects):
        raise RuntimeError("Registration read-back differs from requested settings")
    return {
        "clientId": app["appId"],
        "tenantId": TENANT,
        "redirectUris": redirects,
        "scope": "access_as_agent",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--configure", action="store_true", help="Create/configure the project app only"
    )
    parser.add_argument("--redirect", action="append", type=callback, default=[])
    args = parser.parse_args()
    if args.configure and not args.redirect:
        parser.error("--configure requires the verified --redirect URI")
    try:
        directory = Directory()
        if args.configure:
            result = configure(directory, args.redirect)
        else:
            app = inspect(directory)
            result = {"directoryRead": True, "registration": app}
            try:
                me = directory.call("me?$select=id,userType")
                result["signedInUser"] = me
            except RuntimeError:
                result["signedInUser"] = "Not available for this identity"
        print(json.dumps(result, indent=2))
    except RuntimeError as error:
        raise SystemExit(str(error)) from None


if __name__ == "__main__":
    main()
