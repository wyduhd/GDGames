# Godot 物理系统与节点选型

- 适用项目：P1_Forgger；节点选型原则也适用于其他 Godot 4.x 项目。
- 版本：工程声明 `4.7`；本机 `Godot --version` 返回 `4.7.stable.official.5b4e0cb0f`。
- 相关文件：`GDProjects/P1_Forgger/forgger/scene/player.gd`、`player.tscn`、`tree.tscn`、`project.godot`。
- 验证情况：已对照当前工程文件、本机版本及 Godot 官方文档；以下场景和脚本是独立学习示例，未接入工程或运行交互验证。

## 当前工程与基本原理

截至 2026-11-21，`player.tscn` 根节点为 `CharacterBody2D`，`tree.tscn` 根节点为 `StaticBody2D`，两者都有矩形碰撞形状。玩家在 `_physics_process` 中执行 `velocity = direction * speed` 和 `move_and_slide()`，当前 `speed = 100`，表示期望速度为每秒 100 像素。具体调用过程见 [为什么 move_and_slide 能产生碰撞](move_and_slide为何产生碰撞.md)。

初次讨论时，两者的根节点都是 `Node2D`，没有碰撞形状，玩家使用 `position += direction * speed` 且 `speed = 2`，表示每物理帧移动 2 像素。这个旧写法会随物理更新频率改变实际速度，也不执行带碰撞检测的移动。

`_physics_process` 决定代码执行的时机，不会让普通 `Node2D` 自动获得碰撞能力。物理系统涉及三个不同问题：

1. **形状与检测**：两个对象是否接触或重叠？
2. **运动与响应**：碰撞后阻挡、滑动、弹跳，还是只触发游戏事件？
3. **游戏规则**：玩家死亡、得分、通关等由游戏代码决定。

图片负责显示，碰撞形状负责几何边界，物理节点决定检测与运动方式。常见组合是“物理节点 + Sprite2D + CollisionShape2D”；形状节点应直接挂在相应物理节点下，并实际设置 Shape 资源。单给普通 `Node2D` 加一个 `CollisionShape2D`，不能把它变成物理体。

参考：[官方物理系统介绍](https://docs.godotengine.org/en/stable/tutorials/physics/physics_introduction.html)。

## 按需求选择节点

| 需求 | 节点 | 谁决定移动 | Frogger 中的例子 |
| --- | --- | --- | --- |
| 只显示图像或组织场景 | `Node2D` / `Sprite2D` | 游戏代码或动画 | 背景、装饰树 |
| 检测进入、离开、重叠，不提供实体阻挡 | `Area2D` | 游戏代码或动画 | 致命车辆、河流危险区、终点 |
| 固定障碍，不被碰撞推走 | `StaticBody2D` | 通常保持不动 | 挡路的树、石头、边界 |
| 精确控制移动，同时需要碰撞阻挡 | `CharacterBody2D` | 游戏代码设置速度并调用移动 API | 玩家、需要避障的敌人 |
| 由力、重力、冲量和碰撞模拟运动 | `RigidBody2D` | 物理引擎 | 会滚动的石头、可撞飞的箱子 |
| 按预定路线或动画移动，并影响沿途物理体 | `AnimatableBody2D` | 游戏代码或动画 | 移动门、升降台、实体移动障碍 |

### Area2D：感应器

`Area2D` 本身不会挡住玩家，也不会让玩家自动死亡。它通知游戏“发生了重叠”，之后执行什么规则由脚本决定。车辆碰到玩家就判负时，车辆使用 `Area2D` 往往比模拟真实车祸更直接。

- 检测 `CharacterBody2D`、`RigidBody2D` 等物理体：使用 `body_entered` / `body_exited`。
- 检测另一个 `Area2D`：使用 `area_entered` / `area_exited`。
- 检测方开启 `monitoring`；被其他 Area 检测的 Area 需要开启 `monitorable`。
- 区域也能覆盖重力、阻尼等物理参数，但这不等于自动实现游泳或浮力。`CharacterBody2D` 的重力和水中行为仍需自行编写。

参考：[Area2D](https://docs.godotengine.org/en/stable/classes/class_area2d.html)。

### CharacterBody2D：按游戏规则移动

玩家和敌人都可以使用它；“Character”并不限定为人形角色。它提供移动和碰撞处理 API，但不会自动应用重力，也不会自动实现跳跃、加速度或受到击退。

- `move_and_slide()` 根据 `velocity` 移动，并处理沿障碍滑动。俯视移动适合设置 `MOTION_MODE_FLOATING`。
- `move_and_collide(motion)` 接受一段位移，遇到碰撞时返回碰撞信息；后续反弹、继续运动或其他响应由代码处理。
- `velocity` 的单位是像素/秒，交给 `move_and_slide()` 时不乘 `delta`。
- `move_and_collide(velocity * delta)` 的参数是位移，因此这里需要乘 `delta`。
- 直接修改 `position` 会绕过上述移动 API 对沿途碰撞的处理；即使节点已经改成 `CharacterBody2D`，也不能只靠改类型就实现移动阻挡。

参考：[CharacterBody2D](https://docs.godotengine.org/en/stable/classes/class_characterbody2d.html)、[官方物理系统介绍：角色碰撞响应](https://docs.godotengine.org/en/stable/tutorials/physics/physics_introduction.html#character-collision-response)。

### RigidBody2D：模拟物理运动

需要物体滚动、坠落、相互挤压和弹跳时使用。通过质量、摩擦、弹性等参数决定物理表现；持续推力使用 `apply_central_force()`，一次踢击或爆炸冲击可使用 `apply_central_impulse()`。

不要把每帧修改 `position` 当成刚体的日常移动方式，否则会与模拟争夺状态。需要直接调整物理状态时，优先了解 `_integrate_forces()`。俯视场景若不需要向下掉落，可以关闭相应刚体的重力影响；游戏仍需自行定义“掉进河里”的规则。

参考：[RigidBody2D](https://docs.godotengine.org/en/stable/classes/class_rigidbody2d.html)。

### StaticBody2D 与 AnimatableBody2D

`StaticBody2D` 适合固定障碍。虽然能改它的坐标，但这种移动是把它传送到新位置，不会按沿途运动影响其他物理体。其 `constant_linear_velocity` 可模拟传送带表面的运动，不会让节点自身沿地图移动。

移动门、平台等需要按路线移动并影响其他物理体时，使用 `AnimatableBody2D`。通过动画控制时，应使用物理处理模式，并留意默认开启的 `sync_to_physics`；该同步选项不应与 `move_and_collide()` 混用。

**本项目的木头需要单独区分**：俯视 Frogger 中“青蛙站在木头上随木头漂流”，通常更适合用 `Area2D` 判断搭乘，再由游戏代码给玩家叠加木头的速度。单纯换成 `AnimatableBody2D` 不会自动建立俯视场景里的搭乘关系。横版平台游戏有明确地板接触时，才更容易使用 `CharacterBody2D` 的移动平台跟随功能。

参考：[StaticBody2D](https://docs.godotengine.org/en/stable/classes/class_staticbody2d.html)、[AnimatableBody2D](https://docs.godotengine.org/en/stable/classes/class_animatablebody2d.html)。

### 根节点改类型后，Tree 仍然是场景吗

仍然是。场景是以一个根节点组织起来、可以保存并实例化的一棵节点树；根节点可以是 `Node2D`、`StaticBody2D`、`CharacterBody2D`、`Control` 等，并不要求必须是普通 `Node2D`。

在当前项目中，需要区分三个概念：

- `tree.tscn`：保存整棵节点树的场景文件。
- `Tree`：该场景根节点的名称。
- `Node2D` 或 `StaticBody2D`：根节点的类型，决定它具备什么功能。

把根节点改为 `StaticBody2D` 并保存后，`tree.tscn` 仍是树场景，也仍能放进 `game.tscn` 并创建多份实例。编辑器新建场景时的“2D Scene”按钮只是快速创建一个 `Node2D` 根节点，并不是规定场景必须使用这种根节点。

可在独立示例中将根节点改为 `StaticBody2D` 后保存，重新打开该 `.tscn`，并将其拖入另一场景确认仍可实例化。此编辑器操作尚未实际执行。

参考：[Godot 官方：Nodes and Scenes](https://docs.godotengine.org/en/stable/getting_started/step_by_step/nodes_and_scenes.html)。

### 为什么改 Tree 根节点，而不是它的 Sprite2D

Godot 场景本身没有一个独立的“节点类型”；这里说“把树场景改成 StaticBody2D”，指将场景的根节点 `Tree` 从 `Node2D` 改成 `StaticBody2D`。`Tree` 是节点名称，`StaticBody2D` 是节点类型。

`Sprite2D` 负责绘制树的图片，`StaticBody2D` 负责物理碰撞，两者都继承自 `Node2D`，但彼此不是继承关系。更改类型是替换节点能力，不是叠加能力：把现有 `Sprite2D` 直接改成 `StaticBody2D` 后，新节点本身不再负责绘制原来的图片。

对于当前只有一张图片的树，推荐以下简单结构：

```text
Tree (StaticBody2D)       ← 整棵树的物理对象与统一坐标
├── Sprite2D             ← 树的外观
└── CollisionShape2D     ← 实际阻挡范围，必须设置 Shape
```

移动或实例化根节点时，图片和碰撞形状随同一个对象一起放置。还可以只调整图片位置或外观，而不改变碰撞形状；例如只让树干阻挡角色，树冠保持可遮挡的视觉效果。

**物理体不必作为场景根节点。** 保留当前根节点，另加物理子节点也有效，适合需要在根节点统一组织多个功能的场景：

```text
Tree (Node2D)
├── Sprite2D
└── StaticBody2D
    └── CollisionShape2D
```

两种结构都可以实现树的阻挡。当前简单的树使用第一种结构能少一层节点。关键要求是 `CollisionShape2D` 直接属于相应的物理节点，不能把它直接挂在普通 `Sprite2D` 下就期待产生物理阻挡。

可在独立示例中验证：移动 `Tree` 根节点，图片和形状应一起移动；仅移动 `Sprite2D`，形状应保持原位。运行时让使用碰撞移动 API 的玩家接近树，实际阻挡边界应由形状而不是图片轮廓决定。此验证尚未实际运行。

参考：[Sprite2D](https://docs.godotengine.org/en/stable/classes/class_sprite2d.html)、[CollisionShape2D](https://docs.godotengine.org/en/stable/classes/class_collisionshape2d.html)。

## 最小学习实例：被树挡住，进入危险区时收到通知

建议在工程内单独建立 `res://examples/physics_selection/physics_selection.tscn`，并给示例玩家新建脚本；以下仅说明搭建方式，没有修改现有角色场景或脚本。

```text
PhysicsSelection (Node2D)
├── Player (CharacterBody2D)
│   ├── Sprite2D
│   └── CollisionShape2D
├── Tree (StaticBody2D)
│   ├── Sprite2D
│   └── CollisionShape2D
└── Danger (Area2D)
    └── CollisionShape2D
```

给三个 `CollisionShape2D` 分别指定矩形或圆形 Shape，并将对象放在不相互重叠的位置。示例 Sprite 可使用工程现有图片。Player 加入 `player` 分组，Danger 开启 `monitoring`。

示例玩家完整脚本如下，沿用工程已有的 `left/right/up/down` 输入动作：

```gdscript
########## AI设计 #############
extends CharacterBody2D

@export var speed: float = 120.0

func _ready() -> void:
	motion_mode = CharacterBody2D.MOTION_MODE_FLOATING

func _physics_process(_delta: float) -> void:
	var direction := Input.get_vector("left", "right", "up", "down")
	velocity = direction * speed
	move_and_slide()
########## AI结束 #############
```

示例 Danger 完整脚本如下，只打印检测结果：

```gdscript
########## AI设计 #############
extends Area2D

func _ready() -> void:
	body_entered.connect(_on_body_entered)

func _on_body_entered(body: Node2D) -> void:
	if body.is_in_group("player"):
		print("玩家进入危险区")
########## AI结束 #############
```

### 碰撞层与遮罩

`Collision Layer` 表示“我属于哪些类别”，`Collision Mask` 表示“我要检测哪些类别”。它们可以同时勾选多个层。为此示例采用以下约定，数字指 Inspector 中的层编号：

| 对象 | Layer 勾选 | Mask 勾选 |
| --- | --- | --- |
| Player | 1（Player） | 2（World） |
| Tree | 2（World） | 无 |
| Danger | 3（Hazard） | 1（Player） |

Player 的 Mask 包含 Tree 的 Layer，所以移动时会受树阻挡。Danger 的 Mask 包含 Player 的 Layer，所以它能检测玩家进入；不需要为了这个单向区域检测，再把 Player 的 Mask 加上 Hazard。Layer/Mask 只负责筛选，不能让 `Area2D` 获得实体阻挡能力。

### 验证步骤与预期结果

1. 用 F6 运行独立示例场景，开启 Debug 菜单中的 Visible Collision Shapes，确认形状覆盖预期位置。
2. 按 WASD 或方向键走向树：不能穿过；斜向接触时可沿边缘滑动。
3. 走进 Danger：不会被挡住，输出一次“玩家进入危险区”；离开后再次进入，应再次输出。
4. 临时取消 Danger 的 Mask 第 1 层：进入区域不再输出，恢复后再次验证。
5. 临时取消 Player 的 Mask 第 2 层：玩家可穿过树；恢复后重新运行。

这些是待执行的验证步骤与预期结果，不代表已经实际运行通过。

## 物理帧、查询与 3D 后端

参与物理碰撞的移动通常放在 `_physics_process`，默认每秒 60 次。`_process` 随画面帧率调用，适合纯显示更新。若仅用 `Node2D` 做无需阻挡的移动，以像素/秒定义速度时应使用 `position += direction * speed * delta`；这仍不会自动获得碰撞阻挡。

射线检测、视线、交互方向可使用 `RayCast2D`；需要检测一段运动中有体积的形状可了解 `ShapeCast2D`。绳索、铰链等物理约束可进一步了解 Joint 节点。高速小物体可能漏过离散的重叠检测：刚体可以评估 CCD，其他运动方式应按需求使用射线或形状扫掠，不能认为 `Area2D` 信号总能捕捉沿途每个对象。

3D 中有对应的 `Area3D`、`StaticBody3D`、`CharacterBody3D`、`RigidBody3D`、`AnimatableBody3D`。本工程虽然设置了 `3d/physics_engine="Jolt Physics"`，但该设置选择的是 3D 物理后端，不改变本项目 2D 节点的选型。选择 Jolt/Godot Physics 与选择角色体/刚体属于不同层次的问题；对当前 2D 学习项目，优先掌握节点、形状、移动 API、层和遮罩即可。

参考：[物理帧与画面帧](https://docs.godotengine.org/en/stable/tutorials/scripting/idle_and_physics_processing.html)、[RayCast2D](https://docs.godotengine.org/en/stable/classes/class_raycast2d.html)、[Using Jolt Physics](https://docs.godotengine.org/en/stable/tutorials/physics/using_jolt_physics.html)。
