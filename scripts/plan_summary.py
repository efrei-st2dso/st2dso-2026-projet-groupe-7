import json
import sys

plan = json.load(open(sys.argv[1], encoding="utf-8"))
# Only addresses and operations leave the runner; plan values can contain sensitive data.
print(
    json.dumps(
        {
            "resources": [
                {"address": r["address"], "actions": r["change"]["actions"]}
                for r in plan.get("resource_changes", [])
                if r.get("mode", "managed") == "managed"
            ]
        },
        indent=2,
    )
)
