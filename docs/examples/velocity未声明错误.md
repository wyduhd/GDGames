# Identifier "velocity" not declared in the current scope

- 适用项目：P1_Forgger / Godot 4.x；当前工程声明为 Godot 4.7。
- 记录日期：2026-12-13。
- 相关文件：`GDProjects/P1_Forgger/forgger/scene/player.gd`、`player.tscn`、`car.gd`、`car.tscn`。
- 验证情况：已核对保存的脚本、场景类型及官方文档；未在编辑器复现用户报告的错误，未运行交互验证。

## 报错的含义

`错误 (8, 5)` 指第 8 行、第 5 列。`Identifier "velocity" not declared in the current scope` 的意思是：代码使用了名为 `velocity` 的标识符，但在当前位置能访问的变量和继承属性中找不到它。

`velocity` 不是每个节点都能直接使用的通用变量。在 Godot 4 中，`CharacterBody2D` 提供内置的 `velocity: Vector2` 属性；继承它的脚本可以直接使用，无需再次声明。`Area2D`、`Node2D` 没有该内置属性，也没有 `CharacterBody2D.move_and_slide()` 方法。

常见原因包括脚本继承类型不符合预期、变量拼写或大小写不同，以及自定义变量只在另一个函数或代码块内声明。

## 对照当前项目

当前保存的 `scene/player.gd` 第一行是 `extends CharacterBody2D`，第 8 行使用 `velocity = direction * speed`；`player.tscn` 的 Player 节点类型也是 `CharacterBody2D`。这组代码和节点类型匹配，按此内容，`velocity` 可以由父类提供。仅凭磁盘上的这份文件无法确认报错当时的原因。

车辆脚本 `scene/car.gd` 继承 `Area2D`，目前通过修改 `position` 移动。如果把玩家的 `velocity` 和 `move_and_slide()` 代码直接复制进去，就会缺少相应属性和方法。是否改用 `CharacterBody2D` 应由车辆需要检测重叠还是需要物理阻挡决定，并同步匹配场景节点类型。

## 最小实例

以下是对玩家现有移动流程的简化说明，输入动作沿用本工程的 `left`、`right`、`up`、`down`。这是文档片段，没有替换现有脚本：

```gdscript
extends CharacterBody2D

var speed: float = 200.0

func _physics_process(_delta: float) -> void:
	var direction := Input.get_vector("left", "right", "up", "down")
	velocity = direction * speed
	move_and_slide()
```

`velocity` 保存每秒的移动速度，`move_and_slide()` 执行移动并处理碰撞。设置 `velocity` 时不用乘 `delta`。

## 验证步骤

1. 点击编辑器中的报错，确认它属于哪个脚本，再查看该脚本第一行的 `extends`。
2. 对玩家脚本，确认继承和挂载节点都是 `CharacterBody2D`，并核对 `velocity` 的拼写。
3. 保存脚本，查看当前错误列表是否仍报同一个文件、同一位置。若与本文核对的文件一致但仍报错，需要结合编辑器中实际的报错脚本继续定位。
4. 无解析错误后运行玩家场景，按方向键，预期玩家移动；松开方向键，预期停止。

## 参考

- [Godot：CharacterBody2D 的 velocity 与 move_and_slide](https://docs.godotengine.org/en/stable/classes/class_characterbody2d.html)
- [Godot：Area2D](https://docs.godotengine.org/en/stable/classes/class_area2d.html)
