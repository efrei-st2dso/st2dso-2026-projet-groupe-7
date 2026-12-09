#!/usr/bin/env bash
set -euo pipefail
# No account key, SAS, environment dump, state or binary plan in uploaded evidence.
terraform -chdir=terraform init -input=false -lockfile=readonly \
  -backend-config="resource_group_name=${TFSTATE_RESOURCE_GROUP:?}" \
  -backend-config="storage_account_name=${TFSTATE_STORAGE_ACCOUNT:?}" \
  -backend-config="container_name=${TFSTATE_CONTAINER:?}"
