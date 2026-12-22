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
└── AGENTS.md                      # AI 编程工作入口
```

现有项目入口是 [`GDProjects/P1_Forgger/forgger/project.godot`](GDProjects/P1_Forgger/forgger/project.godot)。后续项目在 `GDProjects/` 下分别建立目录，不把新项目的场景、脚本或资源混入 `P1_Forgger`。

开发前请阅读 [开发规范](docs/DEVELOPMENT_GUIDE.md)。项目列表见 [GDProjects 说明](GDProjects/README.md)；可复用的问题解答见 [实例索引](docs/examples/README.md)。
