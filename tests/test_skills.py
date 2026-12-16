import pathlib
import re
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
SKILLS_DIR = REPO_ROOT / "skills"

NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
FRONTMATTER_RE = re.compile(r"\A---\n(.*?)\n---\n", re.S)
REF_LINK_RE = re.compile(r"`(references/[a-z0-9._/-]+\.md)`|\((references/[a-z0-9._/-]+\.md)\)")


def parse_frontmatter(text: str) -> dict[str, str]:
    match = FRONTMATTER_RE.match(text)
    if not match:
        return {}
    fields: dict[str, str] = {}
    current_key: str | None = None
    for raw_line in match.group(1).splitlines():
        if not raw_line.strip() or raw_line.lstrip().startswith("#"):
            continue
        if raw_line.startswith("  ") and current_key:
            continue
        if ":" in raw_line:
            key, val = raw_line.split(":", 1)
            key = key.strip()
            val = val.strip().strip('"').strip("'")
            fields[key] = val
            current_key = key
    return fields


class TestRing0SkillsPackage(unittest.TestCase):
    def test_skills_directory_contains_valid_skills(self) -> None:
        self.assertTrue(SKILLS_DIR.is_dir(), "skills/ directory must exist")
        skill_dirs = sorted(p for p in SKILLS_DIR.iterdir() if p.is_dir())
        self.assertGreaterEqual(len(skill_dirs), 4, "expected at least 4 ring0 skills")
        names = {p.name for p in skill_dirs}
        self.assertIn("ring0", names)
        self.assertIn("ring0-procedures", names)
        self.assertIn("ring0-deploy-agents", names)
        self.assertIn("ring0-github-runners", names)

        for skill_dir in skill_dirs:
            skill_md = skill_dir / "SKILL.md"
            self.assertTrue(skill_md.is_file(), f"missing SKILL.md in {skill_dir.name}")
            content = skill_md.read_text(encoding="utf-8")
            fm = parse_frontmatter(content)
            self.assertIn("name", fm, f"{skill_dir.name}/SKILL.md missing frontmatter name")
            self.assertIn("description", fm, f"{skill_dir.name}/SKILL.md missing frontmatter description")

            name = fm["name"]
            desc = fm["description"]
            self.assertEqual(name, skill_dir.name, f"frontmatter name '{name}' must match folder '{skill_dir.name}'")
            self.assertLessEqual(len(name), 64, f"skill name too long: {name}")
            self.assertRegex(name, NAME_RE, f"invalid skill name format: {name}")
            self.assertGreater(len(desc), 20, f"description too short in {name}")
            self.assertLessEqual(len(desc), 1024, f"description exceeds 1024 chars in {name}")

            # Verify every referenced local file in references/ exists.
            for m in REF_LINK_RE.finditer(content):
                rel_ref = m.group(1) or m.group(2)
                self.assertTrue(
                    (skill_dir / rel_ref).is_file(),
                    f"{skill_dir.name}/SKILL.md references missing file {rel_ref}",
                )

    def test_no_em_dashes_or_stale_commands(self) -> None:
        md_files = [REPO_ROOT / "README.md", REPO_ROOT / "AGENTS.md", *SKILLS_DIR.rglob("*.md")]
        for md_file in md_files:
            text = md_file.read_text(encoding="utf-8")
            rel = md_file.relative_to(REPO_ROOT)
            self.assertNotIn("\u2014", text, f"em dash found in {rel}")
            self.assertNotIn("&" + "mdash;", text, f"html em dash entity found in {rel}")
            self.assertNotIn("ring0 destroy", text, f"invalid subcommand 'ring0 destroy' in {rel}")
            self.assertNotIn("--allowed-domain", text, f"invalid flag '--allowed-domain' in {rel}")
            self.assertNotIn("ring0 snapshot create", text, f"invalid subcommand 'ring0 snapshot create' in {rel}")


if __name__ == "__main__":
    unittest.main()
