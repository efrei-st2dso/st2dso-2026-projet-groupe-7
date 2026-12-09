"""Select the deployed digest, or an explicitly synthetic first-plan preview.

The preview is never applied. Production replans with its freshly built digest.
"""

import json
import re
import sys

PREFIX = "ghcr.io/efrei-st2dso/st2dso-2026-projet-groupe-7@sha256:"


def select(outputs):
    value = outputs.get("image", {}).get("value")
    if value is None or value == "":
        return PREFIX + "0" * 64
    if not isinstance(value, str) or not re.fullmatch(re.escape(PREFIX) + "[0-9a-f]{64}", value):
        raise ValueError("Remote state contains an unexpected image; review required")
    return value


if __name__ == "__main__":
    print(select(json.load(open(sys.argv[1], encoding="utf-8"))))
