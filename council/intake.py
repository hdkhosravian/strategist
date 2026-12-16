"""One reversible, non-persisting interview for the stalled-sales pilot."""

QUESTIONS = {
    "en": (
        "In the last stalled deal, which step can you document?",
        [
            ("The user approved it but budget approval was missing.", "Check budget authority and timing."),
            ("Budget was approved but final signature was missing.", "Identify the signer and missing document."),
            ("It was signed but payment or delivery stalled.", "Check acceptance, settlement and delivery."),
            ("Unknown or another reason.", "Compare the alternatives or supply a redacted timeline."),
        ],
    ),
    "fa": (
        "در آخرین معامله‌ای که متوقف شد، آخرین مرحله‌ای که برایش مدرک دارید کدام بود؟",
        [
            ("کاربر محصول را پسندید، ولی بودجه تأیید نشد.", "اختیار تأیید بودجه و زمان آن را بررسی کنید."),
            ("بودجه تأیید شد، ولی امضای نهایی باقی ماند.", "امضاکننده و مدرک ناقص را مشخص کنید."),
            ("قرارداد امضا شد، ولی پرداخت یا اجرا متوقف ماند.", "پذیرش، تسویه و اجرای قرارداد را بررسی کنید."),
            ("مشخص نیست یا دلیل دیگری داشت.", "گزینه‌ها را مقایسه کنید یا ترتیب رویدادها را بدون نام‌ها بنویسید."),
        ],
    ),
}


def interview(language, choice=None):
    if not isinstance(language, str) or language not in QUESTIONS:
        raise ValueError("language must be en or fa")
    question, answers = QUESTIONS[language]
    if choice is None:
        return {"question": question, "options": [
            {"id": code, "label": answer[0]} for code, answer in zip("ABCD", answers)
        ], "can_skip": True, "saved": False}
    if choice == "skip":
        return {"skipped": True, "saved": False}
    if not isinstance(choice, str) or choice not in ("A", "B", "C", "D"):
        raise ValueError("Choose A, B, C, D or skip")
    label, check = answers["ABCD".index(choice)]
    return {"choice": choice, "answer": label, "next_check": check, "saved": False}
