# GDGames

这是一个持续学习 Godot 引擎的工作区。通过具体游戏项目实践游戏设计、逻辑实现和 Godot 功能，并把开发中的疑难点整理成可复现、可验证的实例解答。

## 目录

```text
GDGames/
├── GameResources/                 # 从不同来源收集、供各项目选用的资源
├── GDProjects/                    # 各个独立的 Godot 学习项目
│   └── P1_Forgger/               # 第一个项目
│       ├── forgger/              # Godot 工程，包含 project.godot
│       └── 课程素材/              # 本项目附带的原始学习素材
├── docs/                          # 通用开发规范与实例解答
└── AGENTS.md                      # AI 问答与开发入口
```

现有项目入口是 [`GDProjects/P1_Forgger/forgger/project.godot`](GDProjects/P1_Forgger/forgger/project.godot)。后续项目在 `GDProjects/` 下分别建立目录，不把新项目的场景、脚本或资源混入 `P1_Forgger`。

开发前请阅读 [开发规范](docs/DEVELOPMENT_GUIDE.md)。项目列表见 [GDProjects 说明](GDProjects/README.md)；可复用的问题解答见 [实例索引](docs/examples/README.md)。

## 换电脑后继续与 AI 协作

首次使用时克隆仓库，已有副本时用 `git pull` 更新。用 AI 编程工具打开包含 [AGENTS.md](AGENTS.md) 的 `GDGames` 根目录。支持自动读取该文件的工具可以直接开始提问，默认使用中文，未指定项目时按 [开发规范第 3 节](docs/DEVELOPMENT_GUIDE.md#3-ai-对话与实例解答) 选择项目。

如果工具没有自动读取仓库规则，可以在新会话中发送这句话。

> 请先阅读仓库根目录的 AGENTS.md、docs/DEVELOPMENT_GUIDE.md 和目标项目的 README.md，按其中的约定回答问题和协助开发。没有其他项目线索时，默认使用 P1_Forgger。

Git 会同步已提交并推送的规则、项目说明和实例。新会话需要用到的设计决定或排错结论，请写入对应文档，聊天记录不会随仓库同步。

默认由 AI 在完成修改和验证后，汇总本次所有变更文件，生成中文提交说明，提交并推送到 GitHub，再核实远端结果。详见 [自动提交与推送](docs/DEVELOPMENT_GUIDE.md#43-自动提交与推送)。换电脑后需要在新电脑上配置 GitHub 身份认证。如果某次只想保留本地改动，可以直接说“这次不要提交和推送”。
