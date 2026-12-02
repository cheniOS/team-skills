"""Build the WorkBuddy upload ZIP from the team-email skill sources."""

from pathlib import Path, PurePosixPath
import posixpath
import re
from urllib.parse import unquote, urlsplit
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo


ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "team-email"
OUTPUT = ROOT / "downloads" / "team-email-workbuddy.zip"
WORKBUDDY_METADATA = """\
display_name: 中英项目邮件助手
display_name_en: Bilingual Project Email Assistant
description_zh: 英文邮件难写，海外来信不知道怎么回？用中文要点起草英文邮件，附中文核对稿。用 8 类模板处理需求评审、接口联调、测试验收和客诉跟进，也能从来信提炼待办和回复重点。适用于产品、后端开发、App 开发、测试、QA、设计、项目管理及客服等岗位。
description_en: Struggling to write or reply to English emails? Turn Chinese notes into English drafts with a Chinese version for review. Use eight templates for requirements reviews, API integration, test sign-off, and customer issue follow-up. Identify action items and reply priorities in incoming emails. For product, backend and app development, testing, QA, design, project management, and customer support teams.
version: "1.0.2"
author: cheniOS
"""
EVAL_SOURCE = "https://github.com/cheniOS/team-skills/blob/main/team-email/evals/cases.json"


def package_files():
    # Paths are relative to the imported skill root. WorkBuddy allows one
    # resource directory below that root.
    skill_text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    header, body = skill_text.removeprefix("---\n").split("\n---\n", 1)
    yield "SKILL.md", f"---\n{header}\n{WORKBUDDY_METADATA}---\n{body}".encode("utf-8")

    references = SKILL / "references"
    for source in sorted(references.rglob("*.md")):
        content = source.read_text(encoding="utf-8")
        content = (
            content.replace("](external-scenarios/", "](")
            .replace("](../../assets/attachments/", "](../templates/")
            .replace("](../evals/cases.json)", f"]({EVAL_SOURCE})")
        )
        if source.parent == references / "external-scenarios":
            content = content.replace("](../external-communication.md#", "](external-communication.md#")
            content = content.replace("](../templates.md#", "](templates.md#")
        yield f"references/{source.name}", content.encode("utf-8")

    for source in sorted((SKILL / "assets" / "attachments").glob("*.csv")):
        yield f"templates/{source.name}", source.read_bytes()


def validate(entries):
    paths = {name for name, _ in entries}
    if len(paths) != len(entries):
        raise ValueError("WorkBuddy package has duplicate paths after flattening.")

    for name, content in entries:
        if len(PurePosixPath(name).parts) > 2:
            raise ValueError(f"WorkBuddy package path is too deep: {name}")
        if not name.endswith(".md"):
            continue

        for link in re.findall(r"\]\(([^)\s]+)\)", content.decode("utf-8")):
            target = urlsplit(link)
            if target.scheme or target.netloc or not target.path:
                continue
            path = posixpath.normpath(posixpath.join(posixpath.dirname(name), unquote(target.path)))
            if path not in paths:
                raise ValueError(f"Broken package link in {name}: {link}")


def main():
    entries = list(package_files())
    validate(entries)
    with ZipFile(OUTPUT, "w") as archive:
        for name, content in entries:
            archive.writestr(ZipInfo(name), content, compress_type=ZIP_DEFLATED)
    print(f"{OUTPUT.relative_to(ROOT)} ({len(entries)} files)")


if __name__ == "__main__":
    main()
