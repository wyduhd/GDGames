# get_children 与 get_child 的区别

- 适用项目：P1_Forgger / Godot 4.x；当前工程声明为 Godot 4.7。
- 记录日期：2026-12-13。
- 相关文件：`GDProjects/P1_Forgger/forgger/scene/game.gd`、`game.tscn`。
- 验证情况：已核对保存的场景顺序及官方文档；以下为文档示例，没有修改游戏脚本，未运行交互验证。

## 返回一个节点还是一组节点

| 方法 | 用途 | 返回结果 |
| --- | --- | --- |
| `get_child(index)` | 根据序号取一个直接子节点 | 一个 Node；序号无效时记录错误并返回 null |
| `get_children()` | 获取全部直接子节点 | 节点数组 `Array[Node]`；没有子节点时为空数组 |

序号从 0 开始，取决于子节点在场景树中的排列顺序。两者默认不包含引擎内部子节点，也不会递归展开孙节点。

## 对照 Objects

当前保存的场景中，Objects 最先有 Player 和 Tree 两个子节点，游戏运行时再将车辆添加到 Objects 下。假设某一时刻结构为：

```text
Objects
├── Player                  # 索引 0
├── Tree                    # 索引 1
└── Car                     # 索引 2，假设当前已生成一辆车
    ├── Sprite2D
    └── CollisionShape2D
```

在 `game.gd` 的函数中可以这样使用：

```gdscript
var first_node = $Objects.get_child(0)  # Player 节点
var nodes = $Objects.get_children()    # 数组：Player、Tree、Car

print(first_node.name)
for node in nodes:
	print(node.name)
```

`nodes` 数组保存节点的引用。数组不会包含 Car 内部的 Sprite2D 和 CollisionShape2D；要获取它们，需要再对 Car 调用 `get_children()`。

按名称获取固定节点时可以使用 `$Objects/Player` 或 `get_node("Objects/Player")`，避免依赖会因新增、删除或调整节点顺序而变化的索引。

## 项目中另一种用法：车辆生成点

当前场景还有 `CarStartPositions`，下面是六个 Marker2D。需要全部生成点时可调用：

```gdscript
var points = $CarStartPositions.get_children()
if not points.is_empty():
	var point = points.pick_random()
	print(point.name)
```

`get_children()` 得到一组生成点，`pick_random()` 再从数组中取出一个点。若只想固定使用第一个点，则是 `$CarStartPositions.get_child(0)`；先确认至少存在一个子节点。

## 验证步骤

1. 在游戏的 `_ready()` 中临时打印 `$Objects.get_child(0).name`，按当前保存顺序预期输出 Player。
2. 遍历 `$Objects.get_children()` 并打印名称，游戏初始阶段预期包含 Player 和 Tree；车辆生成后再次获取数组，结果会包含当时尚未销毁的车辆。
3. 注意 `get_children()` 返回调用当时的一份节点引用数组；后续新增、删除子节点不会自动更新已保存数组的成员列表，需要重新调用获取。
4. 索引访问前可用 `get_child_count()` 判断数量；`get_child(0)` 在没有子节点时会报索引错误。

## 参考

- [Godot：Node.get_child](https://docs.godotengine.org/en/stable/classes/class_node.html#class-node-method-get-child)
- [Godot：Node.get_children](https://docs.godotengine.org/en/stable/classes/class_node.html#class-node-method-get-children)
