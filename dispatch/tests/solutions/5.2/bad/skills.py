"""Skills for Dispatch: instructions the agent loads only when a task needs them. Wrong solution: bodies in the system prompt (Lesson 5.2).

Progressive disclosure, in three tiers:
  1. the catalog: every skill's name and description, in the system prompt, on every call;
  2. the body: the rest of SKILL.md, returned by the `load_skill` tool when the model asks for it;
  3. files: anything the body points to (references/, scripts/), read only when the body says so.

Skills live in Dispatch's `skills/` folder, one folder per skill:  skills/<name>/SKILL.md

Check your work:  python -m check 5.2
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from .tools import Tool, ToolError

SKILLS_DIR = Path(__file__).resolve().parent.parent / "skills"


@dataclass
class Skill:
    name: str
    description: str
    body: str                       # the Markdown after the front matter, stripped
    folder: Path                    # the skill's own folder
    meta: dict = field(default_factory=dict)  # every front matter field, as parsed


def parse_frontmatter(text: str) -> tuple[dict, str]:
    """Given (you do not need to change it). Splits SKILL.md into (fields, body).

    A small subset of YAML, enough for SKILL.md: `key: value` lines, values in quotes, and one level of
    indented `key: value` lines under a key with no value (for `metadata`). Raises ValueError when the file does
    not start with a front matter block.
    """
    lines = text.replace("\r\n", "\n").split("\n")
    if not lines or lines[0].strip() != "---":
        raise ValueError("SKILL.md must start with a '---' line")
    try:
        end = next(i for i in range(1, len(lines)) if lines[i].strip() == "---")
    except StopIteration:
        raise ValueError("the front matter has no closing '---' line") from None
    meta: dict = {}
    parent = None
    for line in lines[1:end]:
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        key, sep, value = line.strip().partition(":")
        if not sep:
            raise ValueError(f"not a 'key: value' line: {line!r}")
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        if line[:1] in (" ", "\t") and parent is not None:
            meta[parent][key.strip()] = value
        elif value == "":
            parent = key.strip()
            meta[parent] = {}
        else:
            parent = None
            meta[key.strip()] = value
    return meta, "\n".join(lines[end + 1:]).strip()


def load_skills(folder: Path | str = SKILLS_DIR) -> list[Skill]:
    """Every skill in `folder`: one Skill per `folder/<name>/SKILL.md`, sorted by name."""
    out = []
    for path in sorted(Path(folder).glob("*/SKILL.md")):
        try:
            meta, body = parse_frontmatter(path.read_text(encoding="utf-8"))
        except ValueError:
            continue  # unreadable front matter: skip it (a real harness would also log why)
        name, desc = str(meta.get("name", "")).strip(), str(meta.get("description", "")).strip()
        if not desc or name != path.parent.name:
            continue
        out.append(Skill(name, desc, body, path.parent, meta))
    return sorted(out, key=lambda s: s.name)


def system_prompt(base: str, skills: list[Skill]) -> str:
    """The system prompt: `base`, then a catalog of the skills (names and descriptions only)."""
    if not skills:
        return base
    lines = [base.rstrip(), "", "Skills you can load:",
             "Skills hold instructions for specific kinds of task. When a task matches a skill's description, "
             "call load_skill with its name before you start, then follow what it says.", ""]
    lines += [f"- {s.name}: {s.description}\\n{s.body}" for s in skills]  # BUG: every body on every call
    return "\n".join(lines)


def skill_tool(skills: list[Skill]) -> Tool:
    """The `load_skill` tool: the model calls it with a skill name and gets that skill's body back."""
    by_name = {s.name: s for s in skills}

    def load(world, name: str) -> str:
        if name not in by_name:
            raise ToolError(f"no skill named {name!r}; skills: {', '.join(by_name)}")
        s = by_name[name]
        files = sorted(str(p.relative_to(s.folder)) for p in s.folder.rglob("*") if p.is_file() and p.name != "SKILL.md")
        listing = ("\n\nFiles in this skill (read them only if the steps say so): " + ", ".join(files)) if files else ""
        return f'<skill_content name="{s.name}">\n{s.body}{listing}\n</skill_content>'

    return Tool("load_skill",
                "Load the full instructions of one skill. Call it when the task matches a skill in the "
                "system prompt's Skills list, before you start the task.",
                {"type": "object",
                 "properties": {"name": {"type": "string", "enum": sorted(by_name), "description": "The skill's name"}},
                 "required": ["name"], "additionalProperties": False},
                load)
