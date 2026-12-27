"""Skills for Dispatch: instructions the agent loads only when a task needs them. YOU write this file (Lesson 5.2).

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
    """Every skill in `folder`: one Skill per `folder/<name>/SKILL.md`, sorted by name.

    TODO 1: find each `*/SKILL.md` under folder and parse it with parse_frontmatter.
    TODO 2: skip (do not load) a skill with no description: the model could never know when to use it.
            Skip a skill whose name does not match its folder name, too.
    """
    return []


def system_prompt(base: str, skills: list[Skill]) -> str:
    """The system prompt: `base`, then a catalog of the skills.

    TODO 3: after base, add a short section that says how to load a skill (call load_skill with its name) and
            lists every skill's name and description, one per line. Nothing else from the skill: never its body.
            With no skills, return base unchanged.
    """
    return base


def skill_tool(skills: list[Skill]) -> Tool:
    """The `load_skill` tool: the model calls it with a skill name and gets that skill's body back.

    TODO 4: return Tool("load_skill", <description>, <input schema>, <fn>), effect "read".
            The schema has one required string property, "name", whose "enum" lists the skill names.
            fn(world, name) returns the skill's body. Raise ToolError for a name that is not a skill.
    """
    raise NotImplementedError("TODO 4: build the load_skill tool")
