# Godot 2D 的 Layer 和 Mask 怎么配

适用项目为 P1_Forgger。已用 Godot 4.7 stable 在工程临时副本中验证。以下编号均指检查器里勾选的格子，除非明确写为文件中的整数值。

**Layer 表示我属于哪些层，Mask 表示我检测哪些层。** 判断一次检测时，先找出谁在做检测，再把它的 Mask 和目标的 Layer 对照。只要有一个共同编号，就通过了这个方向的层筛选。

| 想实现的效果 | 检测方的 Mask | 目标的 Layer | 谁负责处理 |
| --- | --- | --- | --- |
| 车发现玩家 | Car 勾 2 | Player 勾 2 | Car 发出 `body_entered(player)` |
| 玩家走到树干前停下 | Player 勾 1 | Tree 勾 1 | Player 调用 `move_and_slide()` |
| 终点发现玩家 | AreaFinish 勾 2 | Player 勾 2 | AreaFinish 发出 `body_entered(player)` |

筛选通过后，还要有有效的碰撞形状，实际发生重叠或移动接触。物理层和画面绘制顺序无关。Godot 有 32 个 2D 物理层，可以多选。在“项目设置 → Layer Names → 2D Physics”里起名只方便识别，仍需在各节点的 Collision 中勾选。见 [Godot 4.7 碰撞层和遮罩](https://docs.godotengine.org/en/4.7/tutorials/physics/physics_introduction.html#collision-layers-and-masks)。

## 读懂项目中的配置

[project.godot](../../GDProjects/P1_Forgger/forgger/project.godot) 将第 1 至 4 层依次命名为 Terrain、Player、Car、Walls。记录时保存的场景配置如下。

| 节点 | 类型 | Layer | Mask |
| --- | --- | --- | --- |
| [Player](../../GDProjects/P1_Forgger/forgger/scene/player.tscn) | CharacterBody2D | 2 | 1、3、4 |
| [Tree](../../GDProjects/P1_Forgger/forgger/scene/tree.tscn) | StaticBody2D | 1 | 空 |
| [Car](../../GDProjects/P1_Forgger/forgger/scene/car.tscn) | Area2D | 1 | 1 |
| [AreaFinish](../../GDProjects/P1_Forgger/forgger/scene/game.tscn) | Area2D | 1 | 1 |
| Borders 下的四面墙 | StaticBody2D | 1 | 1 |

Car、AreaFinish 和边界在这份场景里沿用默认值。即使给第 4 层起名 Walls，墙也不会自动移到第 4 层。如果要区分树和边界，可以把每个边界物理体的 Layer 改为仅勾 4，玩家已勾选 Mask 4。

## 为什么车勾了 Layer 3，玩家也勾了 Mask 3，车辆却没有发信号

假设 Car 的 Layer 只勾 3，Mask 全空。它能被扫描第 3 层的合适检测器发现，自己却没有选择要检测的对象。[game.gd](../../GDProjects/P1_Forgger/forgger/scene/game.gd) 在生成每辆车时连接了这条信号。

```gdscript
car.connect("body_entered", go_to_title)
```

发信号的是 Car。无论是车开向玩家，还是玩家走向车，都看 **Car 的 Mask 和 Player 的 Layer**。选择 `car.tscn` 的根节点 Car，保留 Layer 3，Mask 只勾 2，保持 Monitoring 开启。这样车会检测玩家，也能忽略第 1 层的树和边界。现有 `go_to_title` 收到玩家时会打印“游戏结束”。

玩家的 Mask 勾 3 不能代替车辆的 Mask 勾 2。Car 是检测重叠的 `Area2D`，不会像墙一样挡住玩家。Tree 是 `StaticBody2D`，即使 Tree 的 Mask 为空，只要 Player 的 Mask 包含 Tree 的第 1 层，玩家用 `move_and_slide()` 移动时仍会被树干挡住。

终点和车采用相同的检测方向。若只需终点发现玩家，可让 AreaFinish 的 Mask 只勾 2。若没有其他对象需要检测终点，AreaFinish 的 Layer 可以清空。

### 什么情况下车的 Mask 可以留空

如果改由玩家身上的检测区发现车辆，可以使用下列结构。当前项目的 Player 没有这个子区域。

```text
Player (CharacterBody2D)
├── CollisionShape2D
└── CarSensor (Area2D)       Layer 空，Mask 3，Monitoring 开启
    └── CollisionShape2D
Car (Area2D)                 Layer 3，Mask 空，Monitorable 开启
└── CollisionShape2D
```

此时连接 `CarSensor.area_entered`，回调收到 Car。目标是另一个区域，所以用 `area_entered`。原方案目标是玩家物理体，所以用 `body_entered`。两种设计选一种就够了。参见 [Area2D 的信号和监测属性](https://docs.godotengine.org/en/4.7/classes/class_area2d.html)。

## 为什么文件里写着 collision_mask = 13

每个格子占一个二进制位。第 1、2、3、4 格对应的整数分别为 1、2、4、8。玩家勾了 1、3、4，所以文件存的是 `1 + 4 + 8 = 13`。只勾第 3 格会存成 `4`，直接写 `collision_layer = 3` 会同时勾选第 1、2 格。

可以在检查器完成配置。若要在 [game.gd](../../GDProjects/P1_Forgger/forgger/scene/game.gd) 动态设置，在创建 car 后、加入场景树前使用以下片段。先清空原有选择，避免保留默认的第 1 层。

```gdscript
car.collision_layer = 0
car.set_collision_layer_value(3, true)
car.collision_mask = 0
car.set_collision_mask_value(2, true)
```

检查一个方向的筛选条件可以写成 `(car.collision_mask & player.collision_layer) != 0`。按位与会保留双方共同勾选的格子。这个表达式只检查层，实际重叠可用 `car.overlaps_body(player)` 在物理更新后查询。参见 [CollisionObject2D](https://docs.godotengine.org/en/4.7/classes/class_collisionobject2d.html)。

## 如何复现

1. 在练习副本中运行主场景，打开“调试 → 显示碰撞形状”。每次修改后重新运行，让玩家从区域外进入。持续停留不会每帧重复发出进入信号。
2. 保持 Player 的 Layer 为 2、Car 的 Layer 为 3，按下表调整 Mask。观察输出中的“游戏结束”以及玩家是否受阻。

| Car 的 Mask | Player 的 Mask | Godot 4.7 实测 |
| --- | --- | --- |
| 空 | 1、3、4 | 车未报告玩家进入 |
| 2 | 1、3、4 | 车报告玩家进入一次，玩家能穿过车辆 |
| 2 | 1、4 | 车仍报告玩家进入一次 |

3. 让玩家朝树干移动，保持 Tree 的 Mask 为空。实测 Player 的 Mask 勾 1 时被挡住，取消 1 后穿过。记录时边界也在第 1 层，测试后记得恢复。
4. 在副本中把 AreaFinish 从默认配置改为 Layer 空、Mask 只勾 2。实测玩家进入终点时，输出从没有提示变成“玩家已进入”。

延伸阅读可看 [动态车辆的信号为什么在 Game 中连接](动态车辆信号为什么在Game中连接.md) 和 [为什么 move_and_slide 能产生碰撞](move_and_slide为何产生碰撞.md)。旧实例记录的层号可能不同，调试时以实际运行的场景为准。
