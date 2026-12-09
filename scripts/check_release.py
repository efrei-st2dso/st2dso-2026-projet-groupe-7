"""Validate non-secret prerequisites; governance must also be configured in GitHub."""

import json
import os
import sys

REQUIRED = [
    "ARM_CLIENT_ID",
    "ARM_TENANT_ID",
    "ARM_SUBSCRIPTION_ID",
    "TFSTATE_RESOURCE_GROUP",
    "TFSTATE_STORAGE_ACCOUNT",
    "TFSTATE_CONTAINER",
    "TF_VAR_resource_group_name",
    "TF_VAR_container_app_environment_id",
    "TF_VAR_github_oauth_client_id",
    "TF_VAR_agent_github_ids",
    "ESN_LOGIN",
    "RELEASE_APPROVERS",
    "PROTECTIONS_VERIFIED",
]


def check(env, deployment=False):
    errors = [f"Missing configuration: {k}" for k in REQUIRED if not env.get(k)]
    if env.get("PROTECTIONS_VERIFIED") != "true":
        errors.append("An administrator must verify branch and production protections")
    try:
        approvers = json.loads(env.get("RELEASE_APPROVERS", "[]"))
        agents = json.loads(env.get("TF_VAR_agent_github_ids", "[]"))
        if not isinstance(approvers, list) or len(set(approvers)) < 2:
            errors.append("At least two distinct employee approvers must be designated")
        if (
            not isinstance(agents, list)
            or len(set(agents)) < 2
            or any(
                type(agent) is not int or agent not in {104194626, 124362575, 134039655}
                for agent in agents
            )
        ):
            errors.append("At least two approved employee GitHub IDs required; ESN excluded")
        if env.get("ESN_LOGIN", "").casefold() in {a.casefold() for a in approvers}:
            errors.append("ESN cannot approve production")
    except (ValueError, TypeError, AttributeError):
        errors.append("Approver and agent lists must be JSON arrays")
    if deployment and env.get("GITHUB_ACTOR", "").casefold() == env.get("ESN_LOGIN", "").casefold():
        errors.append("ESN cannot initiate production deployment")
    return errors


if __name__ == "__main__":
    errors = check(os.environ, deployment="--deploy" in sys.argv)
    for error in errors:
        print(error, file=sys.stderr)
    if errors:
        sys.exit(1)
    print(
        "Non-secret production configuration: present. GitHub protections remain external controls."
    )
