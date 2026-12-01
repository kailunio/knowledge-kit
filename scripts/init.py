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

CHINESE = "chinese"
CHINESE_FLAT = "chinese-flat"
LEGACY = "legacy"

# layout -> (directories, content directories)
LAYOUTS = {
    CHINESE: (
        ("会话归档", "会话归档/详情", "会话归档/摘要", "模板"),
        ("会话归档/详情", "会话归档/摘要"),
    ),
    CHINESE_FLAT: (
        ("会话归档", "会话归档/摘要", "模板"),
        ("会话归档", "会话归档/摘要"),
    ),
    LEGACY: (
        ("conversation", "conversation/summary", "template"),
        ("conversation", "conversation/summary"),
    ),
}

SOURCE_TEMPLATES = (
    Path("template/conversation.md"),
    Path("template/conversation-summary.md"),
    Path("template/conversation-import.md"),
)


def layout_directories(vault):
    """Return (layout, directories, content directories) for this vault."""
    chinese_names = LAYOUTS[CHINESE][0]
    legacy_names = LAYOUTS[LEGACY][0]
    has_chinese = any(
        (vault / name).exists() or (vault / name).is_symlink() for name in chinese_names
    )
    has_legacy = any(
        (vault / name).exists() or (vault / name).is_symlink() for name in legacy_names
    )
    if has_chinese and has_legacy:
        raise ValueError("知识库同时存在中文和旧版英文目录，请先检查目录结构")
    if has_legacy:
        return (LEGACY, *LAYOUTS[LEGACY])

    archive = vault / "会话归档"
    if (
        archive.is_dir()
        and not archive.is_symlink()
        and not (vault / "会话归档/详情").exists()
    ):
        rules = vault / "RULES.md"
        old_rules = (
            rules.is_file()
            and not rules.is_symlink()
            and "`会话归档/<UUID>.md`" in rules.read_text(encoding="utf-8")
        )
        if old_rules or any(archive.glob("*.md")):
            return (CHINESE_FLAT, *LAYOUTS[CHINESE_FLAT])
    return (CHINESE, *LAYOUTS[CHINESE])


def require_vault_marker(marker):
    if marker.is_symlink() or not marker.is_file():
        raise ValueError(f"缺少有效的知识库标记：{marker}")
    if marker.read_text(encoding="utf-8") != VAULT_FORMAT:
        raise ValueError(f"知识库格式不受支持：{marker}")


def create_file(path, content):
    with path.open("x", encoding="utf-8", newline="\n") as output:
        output.write(content)


def vault_entry(vault):
    return (
        "# 知识库入口\n\n"
        f"每次处理知识库请求，直接重新读取 Knowledge Kit 的 `{KIT_RULES}`，按其中的规则执行。"
        f"个人库位于 `{vault}`，在该目录查询和归档。"
        "如果规则源或个人库无法访问，报告具体阻塞。\n"
    )


def check_entry_types(vault, directories, rule_files):
    for name in directories:
        directory = vault / name
        if directory.is_symlink() or (directory.exists() and not directory.is_dir()):
            raise ValueError(f"需要一个普通目录：{directory}")

    for relative_path in rule_files:
        path = vault / relative_path
        if path.is_symlink() or (path.exists() and not path.is_file()):
            raise ValueError(f"需要一个普通文件：{path}")


def install_templates(vault, layout, template_files):
    for source, relative_path in zip(SOURCE_TEMPLATES, template_files):
        destination = vault / relative_path
        if destination.exists():
            continue
        content = (REPOSITORY / source).read_text(encoding="utf-8")
        if layout != CHINESE:
            content = content.replace("](../详情/", "](../").replace(
                "](../摘要/", "](摘要/"
            )
        if layout == LEGACY:
            content = content.replace("](摘要/", "](summary/")
        create_file(destination, content)


def initialize(vault, layout, directories, template_files):
    vault.mkdir(parents=True, exist_ok=True)
    marker = vault / VAULT_MARKER
    if marker.exists() or marker.is_symlink():
        require_vault_marker(marker)
    else:
        if any(vault.iterdir()):
            raise ValueError(f"首次初始化需要空目录：{vault}")
        create_file(marker, VAULT_FORMAT)

    check_entry_types(vault, directories, (VAULT_ENTRY, *template_files))
    for name in directories:
        (vault / name).mkdir(exist_ok=True)
    if not (vault / VAULT_ENTRY).exists():
        create_file(vault / VAULT_ENTRY, vault_entry(vault))
    install_templates(vault, layout, template_files)


def check_structure(vault, directories, rule_files):
    require_vault_marker(vault / VAULT_MARKER)
    check_entry_types(vault, directories, rule_files)
    missing = [name for name in directories if not (vault / name).is_dir()]
    missing.extend(str(path) for path in rule_files if not (vault / path).is_file())
    if missing:
        raise ValueError("缺少目录或文件：" + "、".join(missing))
    entry = vault / VAULT_ENTRY
    if str(KIT_RULES) not in entry.read_text(encoding="utf-8"):
        raise ValueError(f"请将 {entry} 中的规则源指向 {KIT_RULES}")


def verify_writes(vault, content_dirs):
    content = "# 知识库写入回读验证\n"
    for name in content_dirs:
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
        layout, directories, content_dirs = layout_directories(vault)
        template_dir = Path(directories[-1])
        template_files = tuple(template_dir / source.name for source in SOURCE_TEMPLATES)
        if not (args.check or args.verify):
            initialize(vault, layout, directories, template_files)
        check_structure(vault, directories, (VAULT_ENTRY, *template_files))
        print(f"结构检查通过：{vault}（布局 {layout}）")
        if args.verify:
            verify_writes(vault, content_dirs)
    except (OSError, RuntimeError, ValueError) as error:
        print(f"知识库操作失败：{error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
