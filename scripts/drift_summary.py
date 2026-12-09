import json
import sys

plan = json.load(open(sys.argv[1], encoding="utf-8"))
print(
    json.dumps(
        {
            "drift": [
                {"address": r["address"], "actions": r["change"]["actions"]}
                for r in plan.get("resource_drift", [])
            ]
        },
        indent=2,
    )
)
