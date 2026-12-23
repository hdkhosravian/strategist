"""The quality of Persian text in an answer.

Rules and tools come from the persian-writing skill (MIT licence, https://github.com/ali2000hos/persian-writing), read
from where it is installed. Its cleaner fixes the typography that code can fix safely; its linter and the list of tells
below find the sentences that only a rewrite can fix, and the engine hands those to a model. Without the skill a small
built-in pass remains. No step here may change a figure or a link: `same_facts` guards both.
"""
import importlib
import os
import re
import sys
import threading
from pathlib import Path

from .committee import LINK

SKILL = Path(os.environ.get("COUNCIL_PERSIAN_SKILL") or Path.home() / ".claude" / "skills" / "persian-writing")
DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩٫٬٪−", "01234567890123456789.,%-")
# A figure with what changes its meaning: a sign, a percent sign, a word of magnitude.
FIGURE = re.compile(r"((?<!\w)[-+])?(\d+(?:[.,/:]\d+)*)\s?(%)?(?:\s?(هزار|میلیون|میلیارد|تریلیون|thousand|million|billion|trillion)(?!\w))?")
TARGET = re.compile(r"\]\(\s*([^)\s]*)")                        # the target of every Markdown link or image, whatever its scheme
BARE = re.compile(r"[a-z][a-z0-9+.-]*://[^\s()\[\]>\"]+|www\.[^\s()\[\]>\"]+", re.I)
ARABIC = str.maketrans({"ي": "ی", "ك": "ک", "٠": "۰", "١": "۱", "٢": "۲", "٣": "۳", "٤": "۴", "٥": "۵", "٦": "۶", "٧": "۷", "٨": "۸", "٩": "۹"})
FA = "\u0600-\u06ff\u200c"
LETTER = "\u0621-\u063a\u0641-\u064a\u067e\u0686\u0698\u06a9\u06af\u06cc"     # letters only: a dash between two digits is a range
START, END = f"(?<![{FA}])", f"(?![{FA}])"                                    # a word boundary that knows the half-space
# What makes Persian read as bureaucratic or machine-made, each with what to do instead (writing-style.md of the skill).
TELLS = (
    (rf"{START}(?:می[‌ ]باش(?:د|ند)|گردید(?:ه است)?|به عمل (?:آورد|آمد)){END}", "copula inflation: write است, شد or کرد"),
    (r"لازم به ذکر است|شایان ذکر است|قابل (?:توجه|ذکر) است که|همان[‌ ]طور که می[‌ ]دانید|باید خاطرنشان کرد",
     "an announcement before the point: cut it and say the thing"),
    (r"نقش (?:بسزایی|به[‌ ]سزایی) (?:ایفا|بازی)|از اهمیت (?:ویژه[‌ ]ای|بالایی|بسزایی) برخوردار|گامی مهم در راستای|جایگاه ویژه[‌ ]ای دارد",
     "inflated significance: give the concrete claim with its figure"),
    (r"در دنیای امروز|در عصر (?:دیجیتال|حاضر)|امروزه با پیشرفت|در نهایت می[‌ ]توان گفت|به طور کلی می[‌ ]توان گفت",
     "a generic opener or closer: start with the point, end with a fact or the next step"),
    (r"در (?:همین )?راستای|در جهت نیل", "usually just برای"),
    (r"نه[‌ ]تنها", "negative parallelism (نه تنها … بلکه): state the claim plainly"),
    (r"که (?:نشان[‌ ]دهنده[‌ ]?ی?|بیانگر|حاکی از|گواهی? (?:است )?بر)\b", "an analysis clause tacked on: give it its own sentence with evidence, or delete it"),
    (r"کارشناسان معتقدند|مطالعات نشان می[‌ ]ده(?:د|ند)|تحقیقات (?:نشان|ثابت)", "an unnamed authority: name the source or drop the appeal"),
    (rf"[{LETTER}] ?[—–] ?[{LETTER}]", "a dash inside Persian prose: use ، or ؛ or start a new sentence"),
    (r"گاهاً|دوماً|سوماً|ناچاراً|خواهشاً", "tanvin on a Persian word: گاهی، دوم اینکه، به‌ناچار"),
    (r"بی[‌ ]نظیر|فوق[‌ ]العاده|منحصر[‌ ]?به[‌ ]?فرد|بی[‌ ]رقیب|مثال[‌ ]زدنی", "empty praise: a specific fact, or nothing"),
)
_loaded, _lock = {}, threading.Lock()


def _tools():
    """(cleaner, linter) of the installed skill, or None when it is not there or does not load."""
    key = str(SKILL)
    if key not in _loaded:
        scripts = SKILL / "scripts"
        try:
            if not (scripts / "persian_cleanup.py").is_file() or not (scripts / "fa_lint.py").is_file():
                raise ImportError("skill not installed")
            if str(scripts) not in sys.path:
                sys.path.insert(0, str(scripts))         # the linter imports the cleaner by its plain name
            _loaded[key] = (importlib.import_module("persian_cleanup"), importlib.import_module("fa_lint"))
        except Exception:                                # a broken or changed skill must not cost the answer
            _loaded[key] = None
    return _loaded[key]


def _facts(text):
    figures = ["".join(part.replace("+", "") for part in found) for found in FIGURE.findall(text.translate(DIGITS))]
    return figures, TARGET.findall(text), BARE.findall(text), text.count("![")


def same_facts(before, after):
    """Whether two versions of a text carry the same figures and the same links, in the same order. A figure counts with
    its sign, its percent sign and its word of magnitude; a link with any scheme, as a Markdown target or bare."""
    return _facts(before) == _facts(after)


def tidy(text):
    """Typography that code can fix: half-spaces, Persian letters and digits, punctuation, spacing. Code blocks and
    table rows stay as they are. Returns the text unchanged when a figure or a link would differ."""
    tools = _tools()
    try:
        fixed = tools[0].edit_persian(text) if tools else text.translate(ARABIC)
    except Exception:
        return text
    return fixed if isinstance(fixed, str) and same_facts(text, fixed) else text


def mark_direction(text):
    """An invisible right-to-left mark before a Persian line that has to begin with a Latin name (an entry of the source
    list, a ticker), so that a chat or Markdown screen lays the line out from the right. The skill offers this for
    exactly that display; a sentence is better rewritten to begin with a Persian word, which `issues` asks for."""
    tools = _tools()
    if not tools:
        return text
    cleaner, out, fenced = tools[0], [], False
    try:
        for line in cleaner.fix_bidi(text).split("\n"):
            fenced ^= line.lstrip().startswith(("```", "~~~"))
            if not fenced and not line.lstrip().startswith(("|", "```", "~~~")):
                prefix = cleaner._LINE_PREFIX.match(line).group(1)
                body = line[len(prefix):]
                # The skill counts the letters of a link's address, which the screen does not show: a source with a long
                # address then counts as a Latin line. Judge the line as it is displayed.
                if cleaner.needs_rlm(re.sub(r"\]\([^)\s]*\)", "]", body)):
                    line = prefix + cleaner.RLM + body
            out.append(line)
    except Exception:
        return text
    fixed = "\n".join(out)
    return fixed if same_facts(text, fixed) else text


def issues(text, limit=40):
    """Passages that need a rewrite, as dict(passage, why): the tells above first, then what the skill's linter reports.
    A line that begins with a link is left to `mark_direction`: a source keeps its name."""
    found, fenced = [], False
    for line in text.splitlines():
        fenced ^= line.lstrip().startswith("```")
        if fenced or line.lstrip().startswith(("|", "```")):
            continue
        bare = LINK.sub("", line)
        for pattern, advice in TELLS:
            match = re.search(pattern, bare)
            if match:
                found.append(dict(passage=bare[max(0, match.start() - 60):match.end() + 60].strip(), why=advice))
    tools = _tools()
    if tools:
        cleaner, lint = tools
        try:
            with _lock:                                  # the linter keeps its findings in module state
                lint.ISSUES.clear()
                masked, lint.CURRENT_TOKENS = cleaner.protect_regions(text)
                lint.check_remaining(masked)
                found += [dict(passage=snippet, why=advice) for kind, _, snippet, advice in lint.ISSUES
                          if kind != "fixable" and not (kind == "bidi-start" and re.match(r"(?:[-*+]|[\d۰-۹]+[.)])?\s*\[", snippet))]
        except Exception:
            pass
    return found[:limit]
