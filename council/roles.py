"""Fixed local calculation roles. Never dispatch a caller-selected command."""
from hashlib import sha256
import json

ROUTE = "local-v1"
OPERATIONS = {"decision": "information", "treasurer": "cash"}


def digest(role, payload):
    if (role not in OPERATIONS or not isinstance(payload, dict)
            or payload.get("op") != OPERATIONS[role]):
        raise ValueError("Expected the calculation assigned to this local role")
    data = json.dumps(payload, sort_keys=True, allow_nan=False, separators=(",", ":"))
    return sha256(data.encode("ascii")).hexdigest()
