"""Read printed skill tags without mistaking references in the rule body for tags."""
import re

TAGS = frozenset({
    "主公技", "君主技", "锁定技", "鎖定技", "限定技", "觉醒技", "覺醒技",
    "使命技", "转换技", "轉換技", "持恒技", "持恆技", "隐匿技", "隱匿技",
    "阵法技", "陣法技", "宗族技", "连招技", "連招技", "势力技", "勢力技",
})
DELIMITERS = " \t\r\n\u200b,，。.:：;；、"
TAG_PATTERN = re.compile(
    r"^(?P<tag>" + "|".join(sorted(TAGS, key=len, reverse=True)) + r")"
    r"(?=$|[\s,，。.:：;；、])"
)


def leading_tags(description, name=""):
    """Only a consecutive keyword header belongs to this skill's declaration.

    Body clauses such as “获得主公的主公技” and “主公技除外” are references.
    Some entries repeat their own skill name before the keyword header.
    """
    text = (description or "").lstrip(DELIMITERS)
    if name and text.startswith(name) and text[len(name):len(name) + 1] in DELIMITERS:
        text = text[len(name):].lstrip(DELIMITERS)
    tags = []
    while True:
        match = TAG_PATTERN.match(text)
        if not match:
            return tags
        tags.append(match["tag"])
        text = text[match.end():].lstrip(DELIMITERS)


def has_initial_lord_skill(initial_skills):
    return any(
        {"主公技", "君主技"}.intersection(
            leading_tags(s.get("description", ""), s.get("name", s.get("skillName", ""))))
        for s in initial_skills
    )
