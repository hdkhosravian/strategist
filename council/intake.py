"""Reversible local questions. The owner chooses the decision topic."""

QUESTIONS = {
    "en": (
        "In the last stalled deal, which step can you document?",
        [
            ("The user approved it but budget approval was missing.", "Check who can release the budget and when. An announced hire cannot establish a sales gap."),
            ("Budget was approved but final signature was missing.", "Identify the signer, missing document and time waiting."),
            ("It was signed but payment or delivery stalled.", "Check acceptance, settlement and delivery. If signed work exceeds staffed capacity, investigate operations first."),
            ("Unknown or another reason.", "Compare the alternatives or supply a redacted timeline."),
        ],
    ),
    "fa": (
        "در آخرین معامله‌ای که متوقف شد، آخرین مرحله‌ای که برایش مدرک دارید کدام بود؟",
        [
            ("کاربر محصول را پسندید، ولی بودجه تأیید نشد.", "اختیار تأیید بودجه و زمان آن را بررسی کنید. اعلام استخدام کمبود فروشنده را ثابت نمی‌کند."),
            ("بودجه تأیید شد، ولی امضای نهایی باقی ماند.", "امضاکننده، مدرک ناقص و مدت انتظار را مشخص کنید."),
            ("قرارداد امضا شد، ولی پرداخت یا اجرا متوقف ماند.", "پذیرش، تسویه و اجرای قرارداد را بررسی کنید. اگر تعهد از توان تحویل بیشتر است، ابتدا عملیات را بررسی کنید."),
            ("مشخص نیست یا دلیل دیگری داشت.", "گزینه‌ها را مقایسه کنید یا ترتیب رویدادها را بدون نام‌ها بنویسید."),
        ],
    ),
}


TOPICS = {
    "sales": QUESTIONS,
    "authority": {
        "en": ("Who last blocked the order, and which record shows that?", [
            ("IT withheld sign-off.", "Check the outstanding technical requirement with IT."),
            ("Finance has no budget.", "Ask the budget holder about the next funding window."),
            ("The user rejected the proposal.", "Verify the user's acceptance criteria and veto rights."),
            ("No documented blocker.", "Request the last approval record before choosing a contact.")]),
        "fa": ("آخرین بار چه کسی سفارش را متوقف کرد و کدام مدرک این را نشان می‌دهد؟", [
            ("فناوری اطلاعات تأیید نکرد.", "شرط فنی باقی‌مانده را بررسی کنید."),
            ("واحد مالی بودجه ندارد.", "زمان تأمین بودجه را از مسئول آن بپرسید."),
            ("کاربر پیشنهاد را رد کرد.", "معیار پذیرش و حق مخالفت کاربر را بررسی کنید."),
            ("مدرکی ندارم.", "پیش از انتخاب مخاطب، آخرین سند تأیید را بخواهید.")]),
    },
    "referrals": {
        "en": ("In comparable purchases with and without a referral, what changed?", [
            ("A service guarantee was enough.", "Test whether service risk explains this purchase."),
            ("Procurement required a referral.", "Check which buyers follow that rule."),
            ("Only referred buyers purchased.", "Compare service terms and buyer selection first."),
            ("No comparable examples.", "Seek a counterexample before generalizing.")]),
        "fa": ("در خریدهای مشابه با معرفی و بدون معرفی چه تفاوتی دیدید؟", [
            ("ضمانت خدمات کافی بود.", "نقش ریسک خدمات را در همین خرید بررسی کنید."),
            ("معرفی شرط تدارکات بود.", "مشخص کنید این قاعده برای کدام خریداران است."),
            ("فقط افراد معرفی‌شده خریدند.", "شرایط خدمات و نحوهٔ انتخاب خریدار را مقایسه کنید."),
            ("نمونهٔ قابل مقایسه ندارم.", "پیش از تعمیم به دنبال نمونهٔ نقض بگردید.")]),
    },
    "offers": {
        "en": ("Which commitment would rule out an otherwise equal offer?", [
            ("Four evenings.", "Screen out A and verify B's travel schedule."),
            ("Travel.", "Screen out B and check A's evening load."),
            ("Both are infeasible.", "Seek a third option with daytime work and no travel."),
            ("Undecided.", "Check flexibility before choosing.")]),
        "fa": ("اگر درآمد برابر باشد، کدام تعهد باعث رد پیشنهاد می‌شود؟", [
            ("چهار عصر کاری.", "گزینهٔ اول را کنار بگذارید و سفر گزینهٔ دوم را بررسی کنید."),
            ("سفر.", "گزینهٔ دوم را کنار بگذارید و ساعت کاری گزینهٔ اول را بسنجید."),
            ("هر دو ناممکن‌اند.", "گزینهٔ سومی با کار روزانه و بدون سفر بخواهید."),
            ("هنوز نمی‌دانم.", "پیش از انتخاب، امکان تغییر شرایط را بررسی کنید.")]),
    },
    "acceptance": {
        "en": ("For “after acceptance”, who approves what, when, and in which signed record?", [
            ("A separate sign-off is required.", "Count from verified acceptance."),
            ("The signed terms equate delivery and acceptance.", "Verify the delivery receipt and date."),
            ("The records conflict.", "Resolve the controlling clause before calculating payment."),
            ("Unknown.", "Request the original clause and approval record.")]),
        "fa": ("طبق عبارت «after acceptance» چه کسی چه چیزی را چه زمانی و در کدام سند امضاشده تأیید می‌کند؟", [
            ("تأیید جداگانه لازم است.", "مهلت را از تاریخ پذیرش تأییدشده حساب کنید."),
            ("طبق سند امضاشده تحویل همان پذیرش است.", "رسید و تاریخ تحویل را بررسی کنید."),
            ("مدارک متناقض‌اند.", "پیش از محاسبهٔ سررسید، بند حاکم را مشخص کنید."),
            ("نامشخص است.", "اصل بند و سند تأیید را بخواهید.")]),
    },
    "loss": {
        "en": ("Which loss band is affordable for experiments costing 2 or 8?", [
            ("Below 2.", "Choose a no-spend test."),
            ("At least 2 but below 8.", "Only the 2-unit experiment fits the cap."),
            ("At least 8.", "Compare information value and keep the no-spend option."),
            ("Prefer not to say.", "Use a no-spend test or compare conditionally at 2 and 8.")]),
        "fa": ("برای آزمایش‌های با هزینهٔ ۲ و ۸ کدام محدودهٔ زیان قابل‌تحمل است؟", [
            ("کمتر از ۲.", "آزمایش بدون هزینه انتخاب کنید."),
            ("از ۲ تا کمتر از ۸.", "فقط آزمایش ۲ واحدی در سقف مجاز است."),
            ("حداقل ۸.", "ارزش اطلاعات و گزینهٔ بدون هزینه را مقایسه کنید."),
            ("ترجیح می‌دهم نگویم.", "آزمایش رایگان یا مقایسهٔ مشروط در مرز ۲ و ۸ را انتخاب کنید.")]),
    },
}


def interview(language, choice=None, topic="sales"):
    if not isinstance(topic, str) or topic not in TOPICS:
        raise ValueError("Unknown interview topic")
    if not isinstance(language, str) or language not in QUESTIONS:
        raise ValueError("language must be en or fa")
    question, answers = TOPICS[topic][language]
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
