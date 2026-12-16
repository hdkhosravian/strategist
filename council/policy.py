"""Input validation for the local ledger. All timestamps compare as UTC strings."""
from datetime import datetime, timezone
import re
import unicodedata


def text(value, field):
    # Format marks such as Persian half-spaces are legitimate inside a word.
    # They cannot stand on their own as a claim, quotation or source locator.
    if (not isinstance(value, str) or "\0" in value or re.search(r"[\ud800-\udfff]", value)
            or not any(unicodedata.category(c)[0] in "LNPS" for c in value)):
        raise ValueError(f"{field} must be nonempty text")
    return value


def key(value, field):
    # Explicit, opaque scope and purpose IDs. Never merge clients by fuzzy matching.
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,63}", value):
        raise ValueError(f"{field} must be an identifier (letters, digits, dot, dash or underscore)")
    return value


def mechanism(value):
    """Normalize a user-assigned retrieval tag, preserving the original note."""
    tag = unicodedata.normalize("NFKC", text(value, "mechanism")).casefold()
    tag = tag.translate(str.maketrans("يك۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩\u200c", "یک01234567890123456789 "))
    return text(" ".join(tag.split()), "mechanism")


def timestamp(value):
    # fromisoformat normalizes malformed offsets such as -03:99 on some runtimes.
    pattern = (r"[0-9]{4}-[0-9]{2}-[0-9]{2}T(?:[01][0-9]|2[0-3]):[0-5][0-9]"
               r"(?::[0-5][0-9](?:[.][0-9]{1,6})?)?(?:Z|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9])")
    if not isinstance(value, str) or not re.fullmatch(pattern, value):
        raise ValueError("Expected an ISO timestamp with time zone")
    try:
        # Python 3.10 accepts only three or six fractional digits in fromisoformat.
        normalized = re.sub(r"[.][0-9]+", lambda m: m[0].ljust(7, "0"), value)
        dt = datetime.fromisoformat(normalized.replace("Z", "+00:00"))
        return dt.astimezone(timezone.utc).isoformat(timespec="microseconds")
    except (ValueError, OverflowError):
        raise ValueError("Expected an ISO timestamp with time zone") from None


def require_save(save_local):
    if save_local is not True:
        raise ValueError("Local persistence requires explicit save_local=true")


def unique_pairs(pairs):
    result = {}
    for k, v in pairs:
        if k in result:
            raise ValueError("Duplicate JSON field")
        result[k] = v
    return result
