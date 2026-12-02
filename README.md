# Knowledge Kit · 跨 Agent 知识库搭建工具包

第一版的功能是归档 AI 会话。接入的 Agent 从 `knowledge-kit` 读取同一份 [归档规则](RULES.md)，把归档写入 Markdown 个人库，你在 Obsidian 中查看。个人库默认放在 `~/knowledge-vault`。

## 初始化

克隆此仓库并在有文件及终端权限的 AI 中打开，然后发送：

> 读当前仓库的 `AGENTS.md`，初始化我的个人知识库 `~/knowledge-vault`。执行结构检查和写入回读验收。告诉我怎样在 Obsidian 里打开它，以及各客户端目前的接入状态。

也可以在仓库根目录手动运行，示例路径可替换：

```sh
python3 scripts/init.py "$HOME/knowledge-vault"
python3 scripts/init.py "$HOME/knowledge-vault" --check
python3 scripts/init.py "$HOME/knowledge-vault" --verify
```

脚本使用 Python 3 标准库。首次初始化需要一个空目录或尚未创建的路径。重复运行会补齐缺失的目录和文件，保留已有内容。`--check` 检查目录、规则源和入口文件，`--verify` 还会在各内容目录写入一条临时 Markdown 记录、读回并清理。

归档有两种模式。对话还没成文时，Agent 现场总结，生成两份互相链接的笔记（详细总结在 `会话归档/详情/`，短摘要在同级 `会话归档/摘要/`）；已经有成文 md 时，直接指定那个文件归档，Agent 只在文首加记录 ID、归档日期等归档头，正文逐字保留，和详细总结一样放在 `会话归档/详情/`；同名短摘要写入 `会话归档/摘要/`。初始化会安装 `AGENTS.md` 和 `模板/`。`AGENTS.md` 记录 Kit 规则源和个人库的位置，用户主目录下的路径使用 `~/` 前缀。

初始化还会安装用户级 `kk` Skill 到 `~/.agents/skills/kk/SKILL.md`，指向本次指定的库和当前仓库的规则文件。重复初始化会刷新由 Knowledge Kit 安装的 `kk`，同名的其他 Skill 会被保留并报告冲突。`--check` 和 `--verify` 只检查个人库。

如果 `~/.workbuddy/skills/` 已存在，初始化也会在其中把 `kk` 软链接到 `~/.agents/skills/kk/`。WorkBuddy 目录中已有的同名项会保留。

直接在本仓库更新 `RULES.md`，Agent 下次执行命令时会重新读取。模板更新可按需合并到个人库。移动 Kit 后，先更新个人库 `AGENTS.md` 中的规则源路径，再重新运行初始化以刷新 `kk`，最后运行 `--verify`。

新归档的文件名以归档日期 `YYYY-MM-DD` 开头。现场总结接记录 UUID，导入 Markdown 接原文件名。详情和摘要使用同一文件名。

## 在 Obsidian 中打开

先完成初始化，再在 Obsidian 的仓库选择界面使用「打开文件夹作为仓库」，选择 `~/knowledge-vault` 或你指定的个人库目录。在 Obsidian 中打开 `AGENTS.md` 查看规则源位置，并确认能看到 `会话归档/` 下的 `摘要/` 和 `详情/`。之后各个 AI 都接到这个 Obsidian Vault，归档结果可以在 Obsidian 里直接查看。

## 开始使用

在能发现 `kk` Skill 且有个人库读写权限的客户端中，发送以下任一命令：

- `保存会话` 保存当前会话。可在命令后加要求，例如 `保存会话 只保留最后确定的方案和验证结果`。
- `保存文档 /path/to/notes.md` 导入指定的 Markdown 文件。也可以在同一条消息上传一个 `.md` 附件，并发送 `保存文档`。客户端需要能读取附件原名及原始字节。

在 Codex 中也可以在命令前加 `$kk` 显式调用，例如 `$kk 保存会话`。归档完成后会回报详情和摘要的路径。

## 客户端接入

先确认日常使用的入口，再按[接入与验收说明](clients/README.md)接到同一个库。脚本的本机读写检查与客户端实测分别记录。

| 客户端 | 一期范围 | 接入说明 |
| --- | --- | --- |
| ChatGPT | 必验 | [ChatGPT](clients/chatgpt.md) |
| Gemini | 必验 | [Gemini](clients/gemini.md) |
| WorkBuddy | 可选 | [接入与验收说明](clients/README.md) |

此版本提供本地文件接入流程和远程接入要求。远程连接服务、客户端账号配置及跨 Agent 实测属于后续接入工作。

## 分享

把此仓库发布到 GitHub 后分享链接即可。使用者可以克隆。如果启用 GitHub 的 Template repository，也可以通过 **Use this template** 创建自己的搭建仓库。个人笔记和访问凭据保存在各自的环境。个人库如果需要用 Git 同步，可以另建私有仓库。

[GitHub 模板仓库说明](https://docs.github.com/en/repositories/creating-and-managing-repositories/creating-a-repository-from-a-template) · [MIT 许可](LICENSE)
