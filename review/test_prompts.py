"""The instructions in council/prompts.py against the code that uses them. No model is called."""
import ast
import re
import string
import unittest
from pathlib import Path

from council import asking, committee, engine, prompts

ROOT = Path(__file__).resolve().parent.parent
TEXTS = {name: text for name, text in vars(prompts).items() if name.isupper() and isinstance(text, str)}


def names(text):
    return {name for _, name, _, _ in string.Formatter().parse(text) if name}


def keys(schema):
    if isinstance(schema, dict):
        for key, value in schema.items():
            yield key.rstrip("?")
            yield from keys(value)
    elif isinstance(schema, list):
        yield from keys(schema[0])


def calls():
    """(place, text name, names given to format, schema) for every model call in the engine and the meeting."""
    for path, module in (("council/engine.py", engine), ("council/committee.py", committee), ("council/asking.py", asking)):
        for node in ast.walk(ast.parse((ROOT / path).read_text(encoding="utf-8"))):
            if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr in ("ask", "_safe")):
                continue
            args = node.args
            if node.func.attr == "_safe":
                if not (args and isinstance(args[0], ast.Attribute) and args[0].attr == "ask"):
                    continue
                args = args[1:]
            if len(args) < 3:
                continue
            used = [n.attr for n in ast.walk(args[1]) if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name) and n.value.id == "prompts"]
            fill = next((n for n in ast.walk(args[1]) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "format"), None)
            schema = ast.unparse(args[2]).split(".")[-1]
            yield f"{path}:{node.lineno}", used, {k.arg for k in fill.keywords} if fill else set(), getattr(module, schema, None) or getattr(committee, schema, None) or getattr(asking, schema)


class PromptTests(unittest.TestCase):
    def test_every_model_call_takes_its_instruction_from_the_prompts_file_and_fills_it_completely(self):
        found = list(calls())
        self.assertGreaterEqual(len(found), 27)
        for place, used, given, _ in found:
            self.assertTrue(used and used[0] in TEXTS, place)
            self.assertEqual(given, names(TEXTS[used[0]]), place)

    def test_every_field_of_a_reply_is_explained_in_its_instruction(self):
        for place, used, _, schema in calls():
            missing = {key for key in keys(schema) if not re.search(rf"\b{re.escape(key)}\b", TEXTS[used[0]])}
            self.assertEqual(missing, set(), f"{place} {used[0]}")

    def test_the_instructions_keep_a_normal_voice_and_ask_nobody_for_their_reasoning(self):
        for name, text in TEXTS.items():
            self.assertNotRegex(text, r"\b(MUST|NEVER|ALWAYS|CRITICAL|IMPORTANT)\b", name)
            self.assertNotRegex(text, r"(?i)(show|explain|write (out|down)) your (reasoning|thinking)|step by step, then", name)

    def test_the_hooks_that_other_code_relies_on_are_in_place(self):
        self.assertEqual(prompts.EXPAND.format(operator="actors", help="h", minimum=2).split("'")[1], "actors")
        self.assertTrue(prompts.LENS.format(name="Markets").startswith("Inside the lens 'Markets'"))
        self.assertIn("{today}", prompts.BRIEF)
        self.assertIn("13. A sentence that gives the chance of an event", prompts.EDIT)
        self.assertIn("assumed_point_decided", prompts.WEAKNESSES)


if __name__ == "__main__":
    unittest.main()
