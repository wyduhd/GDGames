# 为什么生成的车辆与 Objects 在同一层

- 适用项目：P1_Forgger / Godot 4.x；工程声明与用户截图为 Godot 4.7。
- 记录日期：2026-12-13。
- 相关文件：`GDProjects/P1_Forgger/forgger/scene/game.gd`、`game.tscn`。
- 验证情况：已核对用户的远程场景树截图、保存的脚本及官方文档；未运行修改后的游戏。

## 原因

当前 `game.gd` 的 `_on_car_timer_timeout()` 调用的是：

```gdscript
$Objects.add_sibling(car)
```

`$Objects` 获取 Game 下名为 Objects 的节点，相当于 `get_node("Objects")`。`add_sibling()` 将新节点添加为调用节点的兄弟节点，共享同一个父节点，因此新车的父节点是 Game，和截图中的层级一致：

```text
Game
├── Objects
│   ├── Player
│   └── Tree
└── Car
```

节点出现在谁的下面，由调用的方法及调用对象共同决定。仅写出 `$Objects` 不代表添加到其内部。

## 最小修改示例

将生成函数中的 `add_sibling` 改为 `add_child`，并让注释描述真实的父子关系：

```gdscript
func _on_car_timer_timeout() -> void:
	var car = car_scene.instantiate()
	# 将新车添加为 Objects 的子节点。
	$Objects.add_child(car)
```

这里复用脚本已有的 `car_scene`。方法名是 `add_child`，注意不是 `add_chlid`。修改后预期为：

```text
Game
└── Objects
    ├── Player
    ├── Tree
    └── Car
```

| 在 game.gd 中的调用 | 新车的父节点 | 与 Objects 的关系 |
| --- | --- | --- |
| `add_child(car)` | Game，即当前脚本的 `self` | 同级 |
| `$Objects.add_child(car)` | Objects | 子节点 |
| `$Objects.add_sibling(car)` | Game，即 Objects 的父节点 | 同级 |

## 验证步骤

1. 按示例修改并保存脚本，停止游戏后重新运行，避免继续查看旧一轮运行的车辆。
2. 等待 CarTimer 超时生成车辆。
3. 在场景面板切换到“远程”，展开 `Game → Objects`，预期新车位于其内部。
4. 如需确认，可临时在添加车辆后执行 `print(car.get_parent().get_path())`，预期路径指向 `/root/Game/Objects`（单独运行当前 Game 场景时）。

本文提供修改方法，没有直接修改游戏脚本。

## 参考

- [Godot：Node.add_child](https://docs.godotengine.org/en/stable/classes/class_node.html#class-node-method-add-child)
- [Godot：Node.add_sibling](https://docs.godotengine.org/en/stable/classes/class_node.html#class-node-method-add-sibling)
