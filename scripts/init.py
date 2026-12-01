#!/usr/bin/env python3
"""Initialize or verify a local personal knowledge base."""

import argparse
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

REPOSITORY = Path(__file__).resolve().parents[1]
VAULT_MARKER = Path(".knowledge-base")
VAULT_FORMAT = "knowledge-base v1\n"
KIT_RULES = REPOSITORY / "RULES.md"
VAULT_ENTRY = Path("AGENTS.md")
SKILL_SOURCE = REPOSITORY / "skills/kk/SKILL.md"
SKILL_MARKER = "<!-- Installed by Knowledge Kit -->"

CONTENT_DIRS = ("会话归档/详情", "会话归档/摘要")
TEMPLATE_DIR = Path("模板")
DIRECTORIES = ("会话归档", *CONTENT_DIRS, str(TEMPLATE_DIR))
SOURCE_TEMPLATES = (
    Path("template/conversation.md"),
    Path("template/conversation-summary.md"),
    Path("template/conversation-import.md"),
)
VAULT_FILES = (VAULT_ENTRY, *(TEMPLATE_DIR / source.name for source in SOURCE_TEMPLATES))


def require_vault_marker(marker):
    if marker.is_symlink() or not marker.is_file():
        raise ValueError(f"缺少有效的知识库标记：{marker}")
    if marker.read_text(encoding="utf-8") != VAULT_FORMAT:
        raise ValueError(f"知识库格式不受支持：{marker}")


def create_file(path, content):
    with path.open("x", encoding="utf-8", newline="\n") as output:
        output.write(content)


def home_relative(path):
    home = Path.home().resolve()
    if path == home or home in path.parents:
        return str(Path("~") / path.relative_to(home))
    return str(path)


def vault_entry(vault):
    return (
        "# 知识库入口\n\n"
        f"每次处理知识库请求，直接重新读取 Knowledge Kit 的 `{home_relative(KIT_RULES)}`，按其中的规则执行。"
        f"个人库位于 `{home_relative(vault)}`，在该目录查询和归档。"
        "如果规则源或个人库无法访问，报告具体阻塞。\n"
    )


def check_entry_types(vault):
    for name in DIRECTORIES:
        directory = vault / name
        if directory.is_symlink() or (directory.exists() and not directory.is_dir()):
            raise ValueError(f"需要一个普通目录：{directory}")

    for relative_path in VAULT_FILES:
        path = vault / relative_path
        if path.is_symlink() or (path.exists() and not path.is_file()):
            raise ValueError(f"需要一个普通文件：{path}")


def install_templates(vault):
    for source in SOURCE_TEMPLATES:
        destination = vault / TEMPLATE_DIR / source.name
        if destination.exists():
            continue
        content = (REPOSITORY / source).read_text(encoding="utf-8")
        create_file(destination, content)


def install_skill(vault):
    destination = Path.home() / ".agents/skills/kk/SKILL.md"
    source = SKILL_SOURCE.read_text(encoding="utf-8")
    content = source.replace("{{KIT_RULES}}", home_relative(KIT_RULES)).replace(
        "{{VAULT}}", home_relative(vault)
    )

    if destination.parent.is_symlink() or destination.is_symlink():
        raise ValueError(f"已有链接占用 kk Skill 路径：{destination}")
    if destination.exists():
        if not destination.is_file():
            raise ValueError(f"需要一个普通文件：{destination}")
        existing = destination.read_text(encoding="utf-8")
        if existing == content:
            return destination
        if SKILL_MARKER not in existing.splitlines():
            raise ValueError(f"已有其他 kk Skill：{destination}")

    destination.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=destination.parent, prefix=".install-") as temp_dir:
        staged = Path(temp_dir) / "SKILL.md"
        create_file(staged, content)
        staged.replace(destination)
    return destination


def link_workbuddy_skill(skill_dir):
    workbuddy_skills = Path.home() / ".workbuddy/skills"
    if not workbuddy_skills.is_dir():
        return

    link = workbuddy_skills / "kk"
    try:
        link.symlink_to(skill_dir, target_is_directory=True)
    except FileExistsError:
        if not link.is_symlink() or link.resolve() != skill_dir.resolve():
            print(f"已保留 WorkBuddy 中同名的 kk：{link}", file=sys.stderr)
            return
    print(f"WorkBuddy kk Skill 已链接：{link} -> {skill_dir}")


def initialize(vault):
    vault.mkdir(parents=True, exist_ok=True)
    marker = vault / VAULT_MARKER
    if marker.exists() or marker.is_symlink():
        require_vault_marker(marker)
    else:
        if any(vault.iterdir()):
            raise ValueError(f"首次初始化需要空目录：{vault}")
        create_file(marker, VAULT_FORMAT)

    check_entry_types(vault)
    for name in DIRECTORIES:
        (vault / name).mkdir(exist_ok=True)
    if not (vault / VAULT_ENTRY).exists():
        create_file(vault / VAULT_ENTRY, vault_entry(vault))
    install_templates(vault)


def check_structure(vault):
    require_vault_marker(vault / VAULT_MARKER)
    check_entry_types(vault)
    missing = [name for name in DIRECTORIES if not (vault / name).is_dir()]
    missing.extend(str(path) for path in VAULT_FILES if not (vault / path).is_file())
    if missing:
        raise ValueError("缺少目录或文件：" + "、".join(missing))
    entry = vault / VAULT_ENTRY
    content = entry.read_text(encoding="utf-8")
    if home_relative(KIT_RULES) not in content and str(KIT_RULES) not in content:
        raise ValueError(f"请将 {entry} 中的规则源指向 {home_relative(KIT_RULES)}")


def verify_writes(vault):
    content = "# 知识库写入回读验证\n"
    for name in CONTENT_DIRS:
        with TemporaryDirectory(dir=vault / name, prefix=".verify-") as probe_dir:
            probe = Path(probe_dir) / "probe.md"
            probe.write_text(content, encoding="utf-8")
            if probe.read_text(encoding="utf-8") != content:
                raise ValueError(f"回读校验失败：{vault / name}")
        print(f"写入、回读和清理通过：{name}/")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("vault", type=Path, help="个人知识库目录")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="检查目录、规则源和入口文件")
    mode.add_argument("--verify", action="store_true", help="检查结构并写入、回读临时记录")
    args = parser.parse_args()

    try:
        vault = args.vault.expanduser().resolve()
        if vault == REPOSITORY or REPOSITORY in vault.parents:
            raise ValueError("个人知识库目录必须位于搭建仓库之外")
        KIT_RULES.read_text(encoding="utf-8")
        if not (args.check or args.verify):
            initialize(vault)
        check_structure(vault)
        print(f"结构检查通过：{vault}")
        if not (args.check or args.verify):
            skill = install_skill(vault)
            print(f"kk Skill 已安装：{skill}")
            link_workbuddy_skill(skill.parent)
        if args.verify:
            verify_writes(vault)
    except (OSError, RuntimeError, ValueError) as error:
        print(f"知识库操作失败：{error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
