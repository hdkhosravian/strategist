"""Private pipe for one fixed calculation. No ledger, model or tool dispatcher."""
import json
import os
from pathlib import Path
import sys


def main():
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from council import roles
    from council.policy import unique_pairs

    task = json.loads(sys.stdin.buffer.read(), object_pairs_hook=unique_pairs)
    result = roles.calculate(task["role"], task["payload"])
    print(json.dumps(dict(pid=os.getpid(), route=roles.ROUTE, nonce=task["nonce"],
                          digest=roles.digest(task["role"], task["payload"]), result=result),
                     allow_nan=False))


if __name__ == "__main__":
    main()
