"""Trusted fixed arithmetic only. Load dependencies before closing the OS boundary."""
import ctypes
import errno
import json
from pathlib import Path
import sys

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from council.partnership import partnership


def restrict():
    """Fail closed without Linux libseccomp. Allow only memory, stdio and runtime housekeeping."""
    lib = ctypes.CDLL("libseccomp.so.2")
    lib.seccomp_init.restype = ctypes.c_void_p
    context = ctypes.c_void_p(lib.seccomp_init(0x00050000 | errno.EPERM))
    if not context:
        raise RuntimeError("Cannot create filter")
    allowed = ("read write close exit exit_group brk mmap munmap mprotect mremap futex "
               "rt_sigreturn sigaltstack rt_sigaction getpid gettid clock_gettime")
    for name in allowed.split():
        number = lib.seccomp_syscall_resolve_name(name.encode())
        if number < 0 or lib.seccomp_rule_add(context, 0x7fff0000, number, 0):
            raise RuntimeError("Cannot configure filter")
    if lib.seccomp_load(context):
        raise RuntimeError("Cannot install filter")


def schedule(arm, packet):
    # UTC timestamps are canonicalized before packet release.
    deadline, available, opening, incoming, due = packet
    short = opening + incoming < due
    delayed = opening < due and available > deadline
    conservative = opening < due and available >= deadline
    return {"first": short, "second": short or conservative,
            "both": short or conservative, "dates": delayed,
            "first_plus_dates": short or delayed}[arm]


def decide(arm, packet):
    if arm.startswith("schedule/"):
        return schedule(arm.split("/")[1], packet)
    if arm == "baseline":
        # Historical diagnostic only. This deliberately weak rule cannot guide a decision.
        return packet["owner"] + packet["fee"] >= 0 and packet["partner"] >= packet["fee"]
    if arm == "simple":
        fee = packet["fee"] * (1 if packet["direction"] == "partner_pays" else -1)
        return packet["owner"] + fee > packet["owner_min"] and packet["partner"] - fee > packet["partner_min"]
    if arm not in ("participation", "strict"):
        raise ValueError("Unknown rule")
    terms = dict(op="partnership", fee_direction=packet["direction"], fee=packet["fee"],
                 owner_margin=packet["owner"], partner_margin=packet["partner"],
                 owner_cost=0, owner_outside=packet["owner_min"], partner_outside=packet["partner_min"],
                 rebate=0, threshold=1, unit=packet["unit"],
                 responses=[dict(name="accept", cost=0, outcomes=[dict(paid=1, probability=1)])])
    result = partnership(terms)
    return result["status"] == "eligible" and (arm != "strict" or not result["selection_required"])


if __name__ == "__main__":
    restrict()
    arm, packets = json.load(sys.stdin)
    print(json.dumps([decide(arm, packet) for packet in packets]))
