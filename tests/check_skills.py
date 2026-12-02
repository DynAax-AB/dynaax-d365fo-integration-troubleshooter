"""Checks that every skill in skills/ is well formed, that every sample has
complete expected findings, and that the repo keeps its house rules.

Run from the repository folder:

    python3 tests/check_skills.py            # offline checks
    python3 tests/check_skills.py --online   # also checks every link opens

Needs only Python 3.9 or later, no extra packages.
"""

import re
import sys
import unittest
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILLS = ROOT / "skills"
ONLINE = "--online" in sys.argv
OWN_REPO_URL = "https://github.com/DynAax-AB/dynaax-d365fo-integration-troubleshooter"
SKILL = SKILLS / "integration-troubleshooter"
CLASSES = SKILL / "references" / "error-classes.md"
SAMPLES = ROOT / "samples"
EXPECTED = SAMPLES / "expected-findings.md"

REQUIRED_SECTIONS = [
    "## When to use this skill",
    "## Ask these first",
    "## How to work through it",
    "## How to answer",
    "## When to hand over to a person",
    "## Ground rules",
    "## Further reading (Microsoft Learn)",
]
NAME_PATTERN = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
LINK_PATTERN = re.compile(r"\[[^\]]*\]\((https?://[^)\s]+)\)")
ALLOWED_LINK_HOST = "https://learn.microsoft.com/"
EXPECTED_PARTS = ["**Failing hop:**", "**Failure class:**", "**Root cause:**", "**Must also cover:**", "**Must not:**"]
CLASS_PARTS = ["**Status:**", "**Signals:**", "**Usual causes**", "**Read-only checks:**", "**Fix options:**"]
SECRET_LINE = re.compile(r'"ClientSecret":\s*"([^"]+)"')
DASHES = ("\u2014", "\u2013")


def skill_dirs():
    return sorted(p for p in SKILLS.iterdir() if p.is_dir())


def parse_frontmatter(text):
    """Reads the simple YAML used in SKILL.md: top-level keys plus one nested map."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        raise ValueError("SKILL.md must start with a '---' frontmatter line")
    try:
        end = lines.index("---", 1)
    except ValueError as exc:
        raise ValueError("frontmatter has no closing '---' line") from exc

    data, current_map = {}, None
    for line in lines[1:end]:
        if not line.strip():
            continue
        key, _, value = line.strip().partition(":")
        value = value.strip().strip('"')
        if line.startswith((" ", "\t")):
            if current_map is None:
                raise ValueError(f"indented line outside a map: {line!r}")
            current_map[key] = value
        elif value:
            data[key], current_map = value, None
        else:
            current_map = data[key] = {}
    return data, "\n".join(lines[end + 1 :])


def links_in(path):
    return LINK_PATTERN.findall(path.read_text(encoding="utf-8"))


class SkillChecks(unittest.TestCase):
    def test_there_are_skills(self):
        self.assertTrue(skill_dirs(), "no skill folders found under skills/")

    def test_frontmatter(self):
        for folder in skill_dirs():
            with self.subTest(skill=folder.name):
                meta, _ = parse_frontmatter((folder / "SKILL.md").read_text(encoding="utf-8"))
                name = meta.get("name", "")
                self.assertEqual(name, folder.name, "name must match the folder name")
                self.assertRegex(name, NAME_PATTERN)
                self.assertLessEqual(len(name), 64)

                description = meta.get("description", "")
                self.assertTrue(description, "description is missing")
                self.assertLessEqual(len(description), 1024, "description is too long")
                self.assertNotRegex(description, r"[<>]", "description must not contain < or >")

                self.assertEqual(meta.get("license"), "MIT")
                extra = meta.get("metadata", {})
                self.assertIsInstance(extra, dict, "metadata must be a map")
                status = extra.get("status", "")
                self.assertTrue(
                    status.startswith("draft") or status == "reviewed",
                    f"status must start with 'draft' or be 'reviewed', got {status!r}",
                )
                self.assertTrue(extra.get("checked-against"), "checked-against is missing")

    def test_body(self):
        for folder in skill_dirs():
            with self.subTest(skill=folder.name):
                text = (folder / "SKILL.md").read_text(encoding="utf-8")
                meta, body = parse_frontmatter(text)
                for heading in REQUIRED_SECTIONS:
                    self.assertIn(heading, body, f"missing section {heading!r}")
                self.assertLess(len(text.splitlines()), 500, "keep SKILL.md under 500 lines")
                if meta["metadata"]["status"].startswith("draft"):
                    self.assertIn("**Draft: Nurlin to review.**", body, "draft banner missing")

    def test_referenced_files_exist(self):
        for folder in skill_dirs():
            with self.subTest(skill=folder.name):
                text = (folder / "SKILL.md").read_text(encoding="utf-8")
                for ref in re.findall(r"`(references/[\w./-]+)`", text):
                    self.assertTrue((folder / ref).is_file(), f"{ref} is mentioned but missing")

    def test_test_questions(self):
        for folder in skill_dirs():
            with self.subTest(skill=folder.name):
                path = folder / "test-questions.md"
                self.assertTrue(path.is_file(), "test-questions.md is missing")
                questions = re.split(r"^### ", path.read_text(encoding="utf-8"), flags=re.M)[1:]
                self.assertTrue(3 <= len(questions) <= 5, f"need 3-5 questions, found {len(questions)}")
                for question in questions:
                    self.assertIn("Must cover:", question, f"no 'Must cover:' under {question.splitlines()[0]!r}")

    def test_skill_links_point_to_learn(self):
        for path in SKILLS.rglob("*.md"):
            for url in links_in(path):
                with self.subTest(file=str(path.relative_to(ROOT)), url=url):
                    self.assertTrue(url.startswith(ALLOWED_LINK_HOST), "skills link only to Microsoft Learn")
                    self.assertNotIn("?", url, "drop tracking or context parameters from links")

    @unittest.skipUnless(ONLINE, "run with --online to check links")
    def test_links_open(self):
        urls = sorted({u for p in ROOT.rglob("*.md") if ".git" not in p.parts for u in links_in(p)})
        urls = [u for u in urls if "..." not in u and "<" not in u]
        # Links to this repo's own GitHub pages (badges, Actions) only open
        # once the repo is public, so they're left out.
        urls = [u for u in urls if not u.startswith(OWN_REPO_URL)]
        for url in urls:
            with self.subTest(url=url):
                request = urllib.request.Request(url, headers={"User-Agent": "skill-link-check"})
                try:
                    with urllib.request.urlopen(request, timeout=20) as response:
                        self.assertEqual(response.status, 200)
                except urllib.error.HTTPError as err:
                    self.fail(f"HTTP {err.code}")


def expected_sections():
    """Returns {sample file name: section text} from expected-findings.md."""
    parts = re.split(r"^## ", EXPECTED.read_text(encoding="utf-8"), flags=re.M)[1:]
    return {p.splitlines()[0].strip(): p for p in parts}


def failure_classes():
    """Returns {class name: section text} from error-classes.md."""
    parts = re.split(r"^## ", CLASSES.read_text(encoding="utf-8"), flags=re.M)[1:]
    return {p.splitlines()[0].strip(): p for p in parts}


def repo_text_files():
    for path in sorted(ROOT.rglob("*")):
        if ".git" in path.parts or "dist" in path.parts or not path.is_file():
            continue
        if path.suffix in {".md", ".txt", ".json", ".yml", ".py"}:
            yield path


class ReferenceChecks(unittest.TestCase):
    def test_every_failure_class_is_complete(self):
        found = failure_classes()
        self.assertGreaterEqual(len(found), 8, "expected all eight failure classes")
        for name, body in found.items():
            with self.subTest(failure_class=name):
                for part in CLASS_PARTS:
                    self.assertIn(part, body, f"{part} missing")

    def test_skill_table_names_every_class(self):
        skill = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        for name in failure_classes():
            with self.subTest(failure_class=name):
                self.assertIn(f"| {name} |", skill, "failure class table in SKILL.md is out of date")


class SampleChecks(unittest.TestCase):
    def test_every_sample_has_expectations(self):
        sections = expected_sections()
        samples = sorted(SAMPLES.glob("*.txt"))
        self.assertTrue(samples, "no samples found")
        self.assertEqual(sorted(sections), [s.name for s in samples], "samples and expected-findings.md differ")

    def test_samples_are_marked_synthetic(self):
        for sample in sorted(SAMPLES.glob("*.txt")):
            with self.subTest(sample=sample.name):
                first = sample.read_text(encoding="utf-8").splitlines()[0]
                self.assertTrue(first.startswith("SYNTHETIC"), "first line must start with SYNTHETIC")

    def test_expectations_are_complete(self):
        classes = set(failure_classes())
        for name, section in expected_sections().items():
            with self.subTest(sample=name):
                for part in EXPECTED_PARTS:
                    self.assertIn(part, section, f"{part} missing")
                failure_class = re.search(r"\*\*Failure class:\*\* (.+)", section).group(1).strip()
                self.assertIn(failure_class, classes, "unknown failure class")

    def test_sample_secrets_are_not_repeated(self):
        """A fake secret in a sample must not appear anywhere else in the repo."""
        secrets = []
        for sample in SAMPLES.glob("*.txt"):
            secrets += SECRET_LINE.findall(sample.read_text(encoding="utf-8"))
        self.assertTrue(secrets, "expected at least one sample with a (fake) exposed secret")
        for path in repo_text_files():
            if path.parent == SAMPLES and path.suffix == ".txt":
                continue
            text = path.read_text(encoding="utf-8")
            for secret in secrets:
                with self.subTest(file=str(path.relative_to(ROOT))):
                    self.assertNotIn(secret, text)


class HouseStyleChecks(unittest.TestCase):
    def test_no_long_dashes(self):
        for path in repo_text_files():
            with self.subTest(file=str(path.relative_to(ROOT))):
                text = path.read_text(encoding="utf-8")
                for dash in DASHES:
                    self.assertNotIn(dash, text, "use commas, colons or parentheses instead of long dashes")


def report_review_markers():
    markers = []
    for path in sorted(ROOT.rglob("*.md")):
        if ".git" in path.parts:
            continue
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if "REVIEW:" in line and "<!--" in line:
                markers.append(f"  {path.relative_to(ROOT)}:{number}")
    if markers:
        print(f"\n{len(markers)} REVIEW notes still open:")
        print("\n".join(markers))


if __name__ == "__main__":
    argv = [a for a in sys.argv if a != "--online"]
    result = unittest.main(argv=argv, exit=False, verbosity=2).result
    report_review_markers()
    sys.exit(0 if result.wasSuccessful() else 1)
