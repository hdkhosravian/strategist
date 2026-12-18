"""Evaluator-only local preregistration. Requires separate custody for real evidence."""
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import tempfile

from council.policy import unique_pairs
from council.registry.trial import runtime
from review import simulation_trial
from council.simulation.journal import digest


def binding(registry):
    return digest([simulation_trial.freeze(registry)["digest"], runtime(),
                   Path(simulation_trial.__file__).read_text(), Path(__file__).read_text(),
                   (Path(__file__).resolve().parents[1] / "docs/simulation-trial.md").read_text()])


def register(path, registry):
    pin = dict(registered=datetime.now(timezone.utc).isoformat(), commitment=binding(registry))
    # No partial or replacement registration. The coordinator keeps this
    # directory private and records the receipt outside the evaluator machine.
    with tempfile.NamedTemporaryFile(dir=path.parent, mode="w") as stream:
        json.dump(pin, stream)
        stream.flush()
        os.fsync(stream.fileno())
        os.link(stream.name, path)
    return pin


def assess(path, registry, outcomes, as_of, exposed=None):
    lock = json.loads(path.read_bytes(), object_pairs_hook=unique_pairs)
    if lock["commitment"] != binding(registry):
        raise ValueError("Changed evaluator, registered batch or predictions")
    pin = simulation_trial.freeze(registry)["digest"]
    return dict(simulation_trial.score(registry, pin, outcomes, as_of, exposed),
                registered_locally=lock["registered"])
