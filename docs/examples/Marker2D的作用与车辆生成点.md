# Marker2D 的作用与车辆生成点

- 适用项目：P1_Forgger / Godot 4.x。
- 验证版本：Godot 4.7.stable.official.5b4e0cb0f，与当前工程配置一致。
- 相关文件：`GDProjects/P1_Forgger/forgger/scene/game.tscn`、`game.gd`、`car.gd`。
- 验证情况：已核对官方文档，并用临时脚本加载实际场景进行无界面验证；没有修改游戏场景或游戏脚本。编辑器显示效果和交互操作留作下述手动验证步骤。

## 作用与原理

`Marker2D` 是用于标记二维位置的节点。可以把它理解成关卡中的一个定位点：设计时在编辑器里摆放，运行时由脚本读取其位置。

它继承自 `Node2D`，因此具有位置、旋转、缩放等变换属性。与普通 `Node2D` 相比，它会在 2D 编辑器中显示十字，便于观察和拖动。节点运行时仍然存在，但其编辑器十字不会作为游戏画面的一部分绘制。

`Marker2D` 没有内置的车辆生成、碰撞检测、角色复活或路径移动逻辑。将它用作“生成点”“复活点”或“巡逻点”，是由节点命名、所在位置和读取它的脚本共同约定的。同一个节点类型可以承担不同用途。

例如，在脚本中写死 `Vector2(198, -93)` 也能指定车辆位置。改用 Marker2D 后，可以直接在关卡画面里拖动生成点，位置会保存在场景中，不必每次调整道路位置都修改脚本。

## 当前项目中的六个标记

当前保存的场景结构如下，省略无关节点：

```text
Game                         Node2D，挂载 game.gd
├── Timer                     Node
│   └── CarTimer              Timer
├── Objects                   Node，放置实际游戏对象
│   ├── Player
│   ├── Tree
│   └── Car                   运行时生成
└── CarStartPositions         Node，集中存放车辆生成点
    ├── Marker2D
    ├── Marker2D2
    ├── Marker2D3
    ├── Marker2D4
    ├── Marker2D5
    └── Marker2D6
```

六个 Marker2D 是六个候选出生位置，不代表六辆车，也不表示车辆会按顺序经过这些点。

| 节点 | 当前 position | 当前车辆脚本得出的方向 |
| --- | --- | --- |
| Marker2D | `(198, -93)` | 向左 |
| Marker2D2 | `(-199, -52)` | 向右 |
| Marker2D3 | `(197, 117)` | 向左 |
| Marker2D4 | `(-201, 166)` | 向右 |
| Marker2D5 | `(199, -115)` | 向左 |
| Marker2D6 | `(-201, -24)` | 向右 |

`x` 决定横向位置，`y` 决定纵向位置。按默认二维坐标方向，向右是 x 增大，向下是 y 增大。上述“向左/向右”来自 `car.gd` 的规则：默认向左；如果出生时 `position.x < 0`，改为向右。Marker2D 自身没有“左车道”“向右行驶”等含义。

`Marker2D2` 等名称只是编辑器生成的节点名称。可以改成 `LeftSpawnUpper` 等更易理解的名称；当前随机选择代码不依赖具体名称，但其他按路径引用它们的代码也要随之核对。

## 对照当前代码理解生成流程

当前 `game.gd` 已经具备以下逻辑。这里增加解释性注释，沿用原来的 `car_scene` 变量：

```gdscript
func _on_car_timer_timeout() -> void:
	# 创建一辆车，此时尚未进入场景树。
	var car = car_scene.instantiate() as Area2D

	# 获取六个直接子节点，再随机选中一个 Marker2D。
	var pos_marker = $CarStartPositions.get_children().pick_random()

	# 把标记的位置复制给车辆。
	car.position = pos_marker.position

	# 加入已经运行的场景树，车辆随后执行 _ready()。
	$Objects.add_child(car)
```

一次定时器触发只生成一辆车。每次选择可以重复，六个标记不会被“消耗”；随机也不保证六次触发刚好覆盖六个点。当前写法要求 `CarStartPositions` 至少有一个子节点，且直接子节点都能提供预期的位置属性，建议只放 Marker2D。

`car.position = pos_marker.position` 是一次位置数值复制。车辆成为 `Objects` 的子节点，不是 Marker2D 的子节点；之后移动标记不会让已经生成的车辆跟着移动，只会影响下一次使用该标记的生成。

对齐的是车辆根节点的原点。如果 Sprite2D 在车辆内部存在偏移，车身图片看起来可能与标记不完全重合，这时应检查车辆内部的节点位置。

当前顺序还与 `car.gd` 的初始化有关：车辆在 `_ready()` 中根据 `position.x` 判断方向，因此需要先设置出生位置，再调用 `add_child()`。如果反过来，车辆可能先在默认位置执行 `_ready()`，随后才被移动到出生点，导致方向判断使用了旧位置。

## position 与 global_position

| 属性 | 含义 |
| --- | --- |
| `position` | 局部位置，在普通 Node2D 父子结构中相对于父节点 |
| `global_position` | 所在画布坐标空间中的全局位置；不等于屏幕像素位置 |
| `rotation` / `rotation_degrees` | 局部旋转，前者用弧度，后者用角度 |
| `scale` | 局部缩放 |
| `gizmo_extents` | 编辑器十字的大小，默认值为 `10.0` |

例如，对于直接的 `Node2D → Marker2D` 父子结构，假设父节点位于 `(100, 50)`，没有旋转和缩放，而标记的 `position` 是 `(20, 10)`，则标记的 `global_position` 为 `(120, 60)`。移动这个 Node2D 父节点，标记也会跟着移动。

当前项目有一个特别需要区分的地方：`CarStartPositions` 和 `Objects` 都是普通 `Node`，不是 `Node2D`。普通 Node 不具备二维变换，并且会中断 CanvasItem 的变换传递；它们下方的二维节点不会隔着这个 Node 继续继承 Game 的位置、旋转和缩放。当前两个分支的位置数值可以直接对应，所以原来的局部位置复制可以正常使用。

如果以后希望整体移动所有生成点，可以把 `CarStartPositions` 改为 Node2D。若生成点与车辆所在父节点的变换不同，不能继续假设两边的 `position` 能直接互换。

例如，**仅当 `Objects` 也改成 Node2D、两者处于同一画布空间时**，以下两行可把标记的全局位置转换成车辆父节点的局部位置，并仍然在入树前设置好车辆位置：

```gdscript
car.position = $Objects.to_local(pos_marker.global_position)
$Objects.add_child(car)
```

当前 Objects 是普通 Node，不能直接调用 `to_local()`。此外，上述转换只解决位置对齐；现有 `car.gd` 根据局部 `position.x` 判断方向，若 Objects 引入位移或旋转，这条方向规则也需要重新设计，例如独立保存每个生成点的行驶方向。

## 旋转、缩放与十字大小

只执行 `car.position = pos_marker.position` 不会复制标记的旋转和缩放。因此，在当前项目中旋转 Marker2D 不会改变车辆行驶方向，放大它也不会放大生成的汽车。

在其他设计中，标记还可以提供朝向。例如将 Marker2D 放在武器枪口处，以它的全局位置确定子弹出生位置，以它旋转后的局部 +X 轴确定射击方向；需要生成脚本和子弹脚本明确读取并使用这些信息。

`gizmo_extents` 调整编辑器中的十字大小，适合标记太小、不易观察时使用。它不会扩大碰撞范围、随机生成范围或车辆尺寸。Marker2D 默认表示一个确定的位置；若要在周围随机生成，需要代码另外计算随机偏移。

## 与其他节点的选择区别

| 节点 | 适合承担的职责 |
| --- | --- |
| Node | 按逻辑组织子节点，无二维变换 |
| Node2D | 表示二维变换，整体移动、旋转、缩放一组二维子节点 |
| Marker2D | 用编辑器十字明确标记二维参考位置 |
| Sprite2D | 绘制图片，例如让玩家看见的出生点图标 |
| Area2D 配合碰撞形状 | 检测角色是否进入某个区域 |

普通 Node2D 也可以充当位置参考；Marker2D 的优势是编辑器里更容易观察，且用途表达更清晰。Marker2D 也可包含子节点，但若只是为了组织并移动一组对象，通常用 Node2D 更直接。

常见应用包括：车辆或敌人出生点、玩家复活点、枪口位置、道具掉落位置、NPC 巡逻目标、镜头目标和过场站位。复活、移动、保存存档、切换镜头等行为都需要对应脚本实现；巡逻点也不会自行连接成路径。

## 验证步骤与结果

已在 Godot 4.7 中使用临时脚本加载项目实际 `game.tscn`，关闭自动处理后逐个读取六个 Marker2D，按现有代码顺序实例化车辆、设置位置并加入 Objects，验证了：

1. 六个直接子节点均为 Marker2D，数量为六。
2. 六辆车各自在加入场景树后，其 `global_position` 与对应标记一致。
3. 六辆车在 `_ready()` 中得到的方向均与上表一致。
4. 改变 Game 的位置，不会带动普通 Node 分组下的 Marker2D，符合 CanvasItem 的变换传递规则。

该验证没有覆盖随机分布、游戏画面、鼠标编辑操作或长时间行驶表现。可在编辑器中继续手动验证：

1. 选中一个 Marker2D，在 2D 视图拖动它或修改 `Transform > Position`；保存场景。
2. 运行主场景，等待该点被随机选中；新车辆应从新的标记位置出现。若需要确定性观察，可临时固定使用 `$CarStartPositions/Marker2D`，验证后恢复随机选择。
3. 修改 `gizmo_extents`，观察十字大小变化，位置数值不变；运行游戏，十字不会作为游戏内容显示。
4. 旋转标记再运行，当前代码下车的方向仍由 `car.gd` 的位置判断决定。
5. 想验证整体移动时，先区分普通 Node 与 Node2D，再观察父节点变换是否会传递给标记。

## 参考

- [Godot：Marker2D](https://docs.godotengine.org/en/stable/classes/class_marker2d.html)
- [Godot：Node2D 的位置与坐标转换](https://docs.godotengine.org/en/stable/classes/class_node2d.html)
- [Godot：CanvasItem 的变换传递规则](https://docs.godotengine.org/en/stable/classes/class_canvasitem.html#description)
- [Godot：Node 的生命周期](https://docs.godotengine.org/en/stable/classes/class_node.html#description)
- [get_children 与 get_child 的区别](get_children与get_child的区别.md)
