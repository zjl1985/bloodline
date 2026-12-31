# Bloodline 快速上手

Bloodline 是为 zsh 编写的命令行编辑器。它沿用 ZLE，在一个 Blood 二进制文件里提供语法高亮、补全、提示符、历史搜索和插件管理。没有接入 AI 模型，也不会把命令发送给模型。

## 先在临时 shell 里试用

在项目根目录使用 Blood 0.0.28 构建，接着打开不读取个人配置的 zsh。

```sh
blood build --release --opt z -o ./bin/bloodline
zsh -f
```

在新 shell 中执行下面两行。输入 `exit` 即可退出这个临时会话。

```zsh
eval "$(./bin/bloodline init zsh)"
bloodline run-tutorial
```

教程支持 `Alt+N`、`Alt+P` 和鼠标翻页，按 `Esc` 退出。想直接体验带动画、瞬态提示符、复制按钮和前导键的组合，可以在项目根目录加载[示例配置](../examples/bloodline.zsh)。

```zsh
BLOODLINE_BIN="$PWD/bin/bloodline"
source ./examples/bloodline.zsh
```

日常使用时，将二进制文件放进 `PATH`，然后在 `~/.zshrc` 里加入 `eval "$(bloodline init zsh)"`。如果已有 `compinit`，先加载它。下面这些开关要放在初始化之前，按需要取消注释。

```zsh
# BLOODLINE_PROMPT=0        # 继续使用 Starship 等提示符
# BLOODLINE_TAB=0           # 保留原来的 Tab 绑定，仍可使用 Alt+/
# BLOODLINE_MOUSE=disabled  # 将鼠标交给终端
# BLOODLINE_ANIMATIONS=0    # 关闭动画
eval "$(bloodline init zsh)"
```

## 常用操作

| 按键或手势 | 作用 |
| --- | --- |
| `→`、`End`、`Ctrl+F` | 在行尾接受整条建议 |
| `Ctrl+→`、`Alt+→` | 接受一个词或一段路径 |
| `Tab`、`Shift+Tab` | 向前或向后浏览候选。预览关闭时 `Shift+Tab` 请求生成补全 |
| `Enter`、`Esc` | 接受选中项回到编辑区，或恢复原始输入 |
| `Alt+A`、`Ctrl+Enter` | 把当前菜单中的所有候选插入命令行 |
| `Alt+/` | 调用独立的 zsh 模糊补全 |
| `Ctrl+R`、`Alt+R` | 搜索历史命令，或找回本次会话被 `Ctrl+C` 取消的草稿 |
| `↑`、`↓` | 根据当前前缀查历史，或者在多行输入中移动 |
| `Shift+方向键` | 扩展选区。再输入括号或引号可以包裹选区 |
| 行首按 `←` | 选择提示符里的目录。用左右键、Home 和 End 移动，回车切换目录 |
| `Alt+T` 或悬停 | 查看命令、变量、路径或选项说明 |
| 单击、拖动、双击、三击 | 定位光标、选区、选词、选行 |
| 右击 | 复制、剪切、粘贴、全选、撤销、重做、打开教程 |

**历史搜索中按 Enter 只回填命令。按 Alt+Enter 或 Ctrl+Enter 会立即执行选中项。** 使用终端的原生粘贴快捷键也可以粘贴多行文本。复制按钮采用 OSC 52，需要终端允许访问剪贴板。

默认鼠标模式为 `smart`。向上滚屏或点击输入区以上的位置会释放鼠标，打字或窗口重新获得焦点后会恢复。在没有菜单和选区时按 `Esc` 可以手动切换。可用 `bloodline mouse --mode simple` 改成只手动切换，或用 `bloodline mouse --mode disabled` 关闭捕获。

## 调整补全

```zsh
bloodline suggestions --auto-suggest false --auto-suggest-inline true
bloodline suggestions set-fuzzy-mode folder-prefixes
bloodline suggestions --sort-order mtime --num-suggestion-rows 8
```

第一行保留行内建议并关闭自动弹窗。第二行要求目录用前缀匹配，普通文件仍可模糊匹配。还可以使用 `all` 或 `none`。在命令行输入 `bloodline ` 后按 Tab 可以查看配置项。

命令没有现成补全时，Tab 可能询问是否生成。选择“是”可能运行目标程序的 `--help`，请只确认可信程序。生成结果为本地 JSON 文件。可以关闭询问，或直接用准备好的帮助文本生成。

```sh
bloodline suggestions flycomp --enabled false
bloodline complete generate --stdin mytool < help.txt
bloodline complete list mytool --query --ver
```

## 跨终端共享历史

默认读取 zsh 历史。下面第一行开启独立 JSONL 日志，第二行按工作目录优先匹配。导入命令只需按需执行一次。

```zsh
bloodline history --backend jsonl
bloodline editor --inline-history-prefer cwd --inline-history-prefer-window 1000
bloodline history import ~/.zsh_history
bloodline history list --limit 10 --json
```

记录包含命令原文、工作目录、主机名、会话 ID、时间、耗时、退出码和管道状态。新文件权限为 `0600`。以空格开头的命令不记入该日志，zsh 自己的历史策略仍然独立生效。请避免把密钥写进命令行。可用 `bloodline history --backend zsh` 切回默认模式。

## 个性化与诊断

```zsh
bloodline set-style --default-theme dark 'matching-char=bold cyan'
bloodline key bind Ctrl+x always=setLeaderKey
bloodline key bind g 'leaderKeyActive=clearBuffer+insertString(git status)+unsetLeaderKey'
bloodline set-cursor --backend bloodline --style '#33ccff' --effect fade --interpolate 12
bloodline settings
bloodline key list Right
```

会话命令只影响当前 shell。要长期保留，请把所需命令放在初始化之后。`bloodline settings --all` 可以查看所有设置。使用 `bloodline perf start` 开始采样，`bloodline perf dump` 查看延迟，`bloodline perf stop` 结束。

[完整配置参考](editor.md)列出了提示符模板、补全引擎、条件绑定、第三方工具、鼠标和终端协议。[插件管理说明](../README.md#plugin-manager)包含本地插件、远程文件、钩子和锁文件的用法。
