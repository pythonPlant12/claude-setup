#!/usr/bin/env python3
"""Stop hook: make sure the reply ends with a correct "Skills used" footer.

Reads the session transcript since the last real user prompt and collects:
- skills invoked with the Skill tool,
- skills injected by hooks (hook output that carries a SKILL.md frontmatter),
- MCP tools called.
Blocks the stop once if the footer is missing or wrong.
"""
import json
import re
import sys

FOOTER = re.compile(r"^Skills used:\s*(.*?)\s*\|\s*MCP:\s*(.*?)\s*$")
FRONTMATTER_NAME = re.compile(r"^---\s*\n(?:.*\n)*?name:\s*[\"']?([\w.:/-]+)", re.M)


def real_prompt(entry):
    if entry.get("type") != "user" or entry.get("isMeta"):
        return False
    content = entry.get("message", {}).get("content")
    return isinstance(content, str) and not content.lstrip().startswith("<")


def hook_texts(attachment):
    """Yield every text a hook injected into context."""
    content = attachment.get("content") or []
    yield from (content if isinstance(content, list) else [content])
    stdout = attachment.get("stdout") or ""
    try:
        payload = json.loads(stdout)
        yield payload.get("hookSpecificOutput", {}).get("additionalContext", "")
        yield payload.get("additionalContext", "") or payload.get("additional_context", "")
    except ValueError:
        yield stdout


def add(items, name):
    if name and name not in items:
        items.append(name)


def collect(entries):
    skills, mcp, last_text = [], [], ""
    for entry in entries:
        kind = entry.get("type")
        if kind == "attachment":
            att = entry.get("attachment", {})
            if att.get("type") in ("hook_success", "hook_additional_context"):
                for text in hook_texts(att):
                    for name in FRONTMATTER_NAME.findall(text or ""):
                        add(skills, f"hook:{name}")
        elif kind == "assistant":
            for block in entry.get("message", {}).get("content") or []:
                if block.get("type") == "tool_use":
                    name = block.get("name", "")
                    if name == "Skill":
                        add(skills, block.get("input", {}).get("skill"))
                    elif name.startswith("mcp__"):
                        add(mcp, ".".join(name.split("__")[1:3]))
                elif block.get("type") == "text":
                    last_text = block.get("text", "")
    return skills, mcp, last_text


def as_set(text):
    return {s.strip() for s in text.split(",") if s.strip()}


def main():
    hook_input = json.load(sys.stdin)
    if hook_input.get("stop_hook_active"):
        return
    entries = []
    for line in open(hook_input["transcript_path"], encoding="utf-8"):
        try:
            entries.append(json.loads(line))
        except ValueError:
            continue
    start = max((i for i, e in enumerate(entries) if real_prompt(e)), default=-1)
    skills, mcp, last_text = collect(entries[start + 1:])
    last_text = hook_input.get("last_assistant_message") or last_text
    expected = f"Skills used: {', '.join(skills) or 'none'} | MCP: {', '.join(mcp) or 'none'}"
    last_line = last_text.rstrip().splitlines()[-1] if last_text.strip() else ""
    match = FOOTER.match(last_line)
    if match and as_set(match.group(1)) == as_set(", ".join(skills) or "none") \
            and as_set(match.group(2)) == as_set(", ".join(mcp) or "none"):
        return
    print(json.dumps({
        "decision": "block",
        "reason": f"Reply with exactly this one line and nothing else: {expected}",
    }))


if __name__ == "__main__":
    main()
