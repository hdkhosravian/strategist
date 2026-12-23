"""Persian text quality: the cleaner, the checker and the guard that keeps figures and links (no model, no network)."""
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from council import persian

INSTALLED = (persian.SKILL / "scripts" / "fa_lint.py").is_file()
BAD = ("در دنیای امروز طلا از اهمیت ویژه‌ای برخوردار می‌باشد. لازم به ذکر است كه قيمت 4,125 دلار است "
       "([منبع](https://a.example.org/x_1)).")


class WithoutTheSkill(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.patches = [mock.patch.object(persian, "SKILL", Path(self.tmp.name)), mock.patch.object(persian, "_loaded", {})]
        for p in self.patches:
            p.start()

    def tearDown(self):
        for p in self.patches:
            p.stop()
        self.tmp.cleanup()

    def test_the_built_in_pass_fixes_letters_and_keeps_figures_and_links(self):
        fixed = persian.tidy(BAD)
        self.assertNotIn("ك", fixed)
        self.assertNotIn("ي", fixed)
        self.assertIn("https://a.example.org/x_1", fixed)
        self.assertTrue(persian.same_facts(BAD, fixed))
        self.assertEqual(persian.mark_direction(fixed), fixed)        # direction marks need the skill

    def test_the_tells_are_found_without_the_skill(self):
        why = " ".join(item["why"] for item in persian.issues(BAD))
        for part in ("copula inflation", "announcement", "inflated significance", "generic opener"):
            self.assertIn(part, why)
        self.assertEqual(persian.issues("قیمت طلا ۴٬۱۲۵ دلار است و در بازهٔ ۲۶–۲۷ ژانویه تغییر نکرد. از سفر برگردید."), [])   # a range and برگردید are fine
        self.assertTrue(persian.issues("قیمت بالا رفت — دلیلش روشن نیست."))

    def test_a_changed_figure_or_link_is_not_the_same_text(self):
        self.assertTrue(persian.same_facts("قیمت ۴٬۱۲۵ دلار می‌باشد", "قیمت 4,125 دلار است"))
        self.assertFalse(persian.same_facts("قیمت ۴٬۱۲۵ دلار است", "قیمت ۴٬۱۵۲ دلار است"))
        self.assertFalse(persian.same_facts("[الف](https://a.example.org/x)", "[الف](https://a.example.org/y)"))
        self.assertFalse(persian.same_facts("در ۳ روز", "در چند روز"))
        # Order, sign, percent and magnitude are part of a figure; a range keeps its two ends.
        for before, after in (("از ۳ تا ۵ روز", "از ۵ تا ۳ روز"), ("تغییر -۵ بود", "تغییر ۵ بود"), ("رشد ۵٪ بود", "رشد ۵ بود"),
                              ("۳ میلیون تومان", "۳ میلیارد تومان"), ("۳ میلیون تومان", "۳ تومان")):
            self.assertFalse(persian.same_facts(before, after), before)
        self.assertTrue(persian.same_facts("بازهٔ ۲۶-۲۷ ژانویه، ۲٫۳۹٪", "بازهٔ ۲۶–۲۷ ژانویه، 2.39 %"))
        # A link of any scheme, as a Markdown target or bare, and an image.
        for after in ("متن [اینجا](javascript:alert(1))", "متن [اینجا](HTTP://b.example.org/)", "متن ftp://b.example.org/x", "متن ![x](https://b.example.org/p.png)",
                      "متن www.b.example.org"):
            self.assertFalse(persian.same_facts("متن", after), after)
        self.assertFalse(persian.same_facts("[الف](https://a.example.org/x) و [ب](https://b.example.org/y)", "[الف](https://b.example.org/y) و [ب](https://a.example.org/x)"))

    def test_a_cleaner_that_changes_a_figure_or_fails_leaves_the_text_alone(self):
        wrong = mock.Mock(edit_persian=lambda text: text.replace("4,125", "4,152"), fix_bidi=lambda text: text + " 7")
        with mock.patch.object(persian, "_tools", return_value=(wrong, None)):
            self.assertEqual(persian.tidy(BAD), BAD)
            self.assertEqual(persian.mark_direction(BAD), BAD)
        broken = mock.Mock(edit_persian=mock.Mock(side_effect=RuntimeError("changed interface")))
        with mock.patch.object(persian, "_tools", return_value=(broken, None)):
            self.assertEqual(persian.tidy(BAD), BAD)


@unittest.skipUnless(INSTALLED, "the persian-writing skill is not installed")
class WithTheSkill(unittest.TestCase):
    def test_typography_is_fixed_and_facts_stay(self):
        text = "قيمت طلا 4,125 دلار است و كتاب ها می شود ([منبع](https://a.example.org/x_1))."
        fixed = persian.tidy(text)
        self.assertIn("می\u200cشود", fixed)
        self.assertIn("کتاب\u200cها", fixed)
        self.assertIn("https://a.example.org/x_1", fixed)
        self.assertTrue(persian.same_facts(text, fixed))
        self.assertNotEqual(text, fixed)

    def test_a_latin_start_is_a_finding_in_prose_and_a_mark_on_a_source(self):
        text = "- RSI روی ۴۱ است و بازار آرام است.\n- [Reuters، ۲۰ دسامبر](https://www.reuters.example.org/a) دربارهٔ بازار طلا نوشت."
        found = persian.issues(text)
        self.assertEqual(len(found), 1)                               # the source keeps its name
        self.assertIn("RSI", found[0]["passage"])
        marked = persian.mark_direction(text)
        self.assertEqual(marked.count("\u200f"), 2)
        self.assertTrue(persian.same_facts(text, marked))
        self.assertEqual(persian.mark_direction(marked), marked)      # once is enough


if __name__ == "__main__":
    unittest.main()
