# 动态车辆的信号为什么在 Game 中连接

- 适用项目：P1_Forgger / Godot 4.x；当前工程声明为 Godot 4.7。
- 相关文件：`GDProjects/P1_Forgger/forgger/scene/game.gd`、`game.tscn`、`car.gd`、`car.tscn`。
- 已在 Godot 4.7 中验证信号传参，并用项目主场景复现和修复车辆隐藏、边界触发“游戏结束”的问题。

## 当前代码表示什么

`game.gd` 每次处理 `CarTimer.timeout` 时实例化一辆车，并执行：

```gdscript
car.connect("body_entered", go_to_title)
```

可拆成三个部分：

| 部分 | 含义 |
| --- | --- |
| `car` | 本次生成的具体车辆实例，是信号的发出者 |
| `"body_entered"` | 这辆车继承自 Area2D 的信号 |
| `go_to_title` | 接收事件的 Callable；在 game.gd 的当前作用域中指向当前 Game 实例的方法 |

Godot 4 中也可以写成：

```gdscript
car.body_entered.connect(go_to_title)
```

在当前 Game 脚本中，显式写出接收者就是：

```gdscript
car.body_entered.connect(self.go_to_title)
```

以上三行是同一连接的不同写法，选择其中一行即可。这里传入 `go_to_title`，是在登记“以后事件发生时要调用的方法”；不要写成 `go_to_title()`，后者是在这一刻直接调用函数。

事件发生时的关系是：

```text
某辆 Car 检测到物理物体进入
    → 这辆 Car 发出 body_entered(body)
    → 当前 Game 实例执行 go_to_title(body)
```

## 为什么没有 connect 也能检测到玩家进入

右侧“信号”面板列出了 Car 从 `Area2D` 继承的 `body_entered`。双击会打开连接窗口。选好接收节点和方法并确认后，编辑器会建立连接，必要时还会在接收脚本中生成函数。保存场景会保存这条连接。单独手写一个名为 `_on_body_entered` 的函数不会自动建立连接。

开启 `monitoring`、碰撞形状有效、车辆的检测遮罩包含玩家所在层时，玩家刚进入区域就会触发引擎的进入处理。[Godot 4.7 的 Area2D 源码](https://github.com/godotengine/godot/blob/4.7-stable/scene/2d/physics/area_2d.cpp#L182-L195)在这里调用 `emit_signal`，无须先检查有没有人连接。`emit_signal` 内部才查找接收者，[没有连接时就直接返回](https://github.com/godotengine/godot/blob/4.7-stable/core/object/object.cpp#L1123-L1132)。这次进入不会留到以后补发。

在临时测试场景里单独实例化项目的 `car.tscn` 和 `player.tscn`，暂停两者的移动脚本，保持物理检测开启。保留回调函数，先不连接。每次操作后等待 4 个物理帧，再查询 `car.overlaps_body(player)` 和回调累计次数。Godot 4.7 的实测结果如下。

| 操作 | body_entered 连接数 | 检测到重叠 | 回调累计次数 |
| --- | ---: | --- | ---: |
| 玩家在车外 | 0 | 否 | 0 |
| 玩家第一次进入 | 0 | 是 | 0 |
| 玩家留在原地，此时连接回调 | 1 | 是 | 0 |
| 玩家离开 | 1 | 否 | 0 |
| 玩家再次进入 | 1 | 是 | 1 |

`overlaps_body()` 查询的是当前重叠状态。`body_entered` 通知的是从未重叠变为重叠的那一次变化。要让 Game 收到第一次进入事件，就在创建车辆时连接好回调。

## 为什么连接时写 go_to_title，调用时才有 body

**生成车辆时**，Game 还不知道谁会进入这辆车的检测区域。`connect()` 的第二个参数需要一个可调用对象（`Callable`）。直接写 `go_to_title`，就把当前 Game 实例和它的这个方法一起交给引擎，供以后调用。

写成 `car.connect("body_entered", go_to_title(body))` 会要求先求出 `go_to_title(body)` 的返回值，再把返回值交给 `connect()`。当前生成函数里没有名为 `body` 的变量。即使手动提供了一个物体，当前的 `go_to_title` 也只会打印信息，没有返回可供连接的函数。

**发生重叠时**，`Area2D` 发出的 `body_entered(body: Node2D)` 自带一个参数，值就是进入区域的节点引用。Godot 调用已连接的方法时按位置传参。可以把 `game.gd` 里原回调的形参改名来验证这一点。

```gdscript
func go_to_title(entered_node: Node2D) -> void:
    print(entered_node.name)
```

玩家进入时，这次调用相当于 Game 执行 `go_to_title($Objects/Player)`。如果检测到的是边界物体，`entered_node` 就指向该边界。形参名只在函数内部使用。与之对照，生成车辆的 `CarTimer.timeout()` 不携带参数，所以 `_on_car_timer_timeout()` 的括号里是空的。

在 Godot 4.7 的独立场景中，将回调形参命名为 `entered_node`。连接完成时回调次数为 0。让同一个 Area2D 先后移到 Player 和 Wall 的位置，回调依次收到对应的 CharacterBody2D 和 StaticBody2D 实例。两次收到的对象都与场景中原节点的引用一致。

## 为什么看不到车，却一直打印“游戏结束”

车辆的显示和物理检测可以分别工作。这次出现了两个问题。

1. `car.tscn` 的根节点 Car 保存了 `visible = false`。每辆新车的 Sprite2D 都随父节点隐藏，但车辆仍会移动，Area2D 仍会检测重叠。在场景树中打开 Car 根节点旁的眼睛并保存场景，即可恢复默认可见状态。
2. 左右生成点的横坐标约为 ±200，正好靠近两侧边界。新车一生成就能检测到边界。输出里的 `letf` 和 `right` 是 `Game/Borders` 下两个 StaticBody2D 的节点名。计时器持续生成新车，每辆车都可能发出一次新的进入信号。旧回调对所有物体都打印“游戏结束”。

下方示例先用 `body != $Objects/Player` 判断传进来的节点是不是玩家。检测到边界时，`return` 只结束本次回调，车辆继续移动。检测到玩家时才打印信息，当前回调没有切换场景或停止游戏。

用主场景的 CarTimer 分别从左右生成车辆，修复前两侧都能复现车辆隐藏和边界误报。修复后在图形模式下验证，两侧生成的车辆都可见，边界信号仍然发出但没有触发结束提示。让玩家与左侧驶来的车辆重叠时打印一次“游戏结束”，该车驶出画面后正常释放。

## 为什么连接放在 Game 中

当前 Game 既负责创建车辆，也拥有响应函数 `go_to_title`。它刚创建完 `car` 就持有这个实例的引用，直接为这辆车接线很自然。之后每生成一辆新车，都要为新实例执行一次连接；给 Car1 接线不会自动给未来创建的 Car2 接到同一个外部 Game 上。

这不是要求 Game 脚本挂在 Car 上。信号连接的两端是对象：来源为一个节点，接收者可以是另一个节点。它也不是把 `game.gd` 加载、挂载或复制到车辆上。

连接代码也不必只能放在 Game：其他对象只要拿到车辆引用和接收者的 Callable，同样可以建立连接。如果移到 `car.gd`，裸写的 `go_to_title` 会在 Car 的作用域中寻找；想调用 Game 的方法，就需要明确取得 Game 引用或由外部传入 Callable。当前由 Game 负责接线，不需要让 Car 假设自己一定被哪一个管理节点使用。

## 能不能通过编辑器点击信号来连接

可以，前提是编辑时能在所编辑的场景中选择信号来源与接收目标。接收方法所属脚本不需要挂在来源节点上。

| 编辑或运行情况 | 合适的连接方式 |
| --- | --- |
| 在 `game.tscn` 中预先放入一个 Car 实例，Game 挂有 game.gd | 选中该 Car 的 `body_entered`，在连接弹窗选择 Game，填写或生成接收方法 |
| 单独打开 `car.tscn`，希望把 Car 的信号接到自身的 car.gd | 可以在当前 Car 场景内用编辑器连接；场景中保存的内部连接会随实例化一起建立 |
| 单独打开 `car.tscn`，希望选择外部游戏场景中的 Game | 当前 Car 场景中没有这个外部 Game，不能直接在该场景的普通连接弹窗中选择它 |
| 当前项目通过 `instantiate()` 在运行时不断生成车辆 | 编辑时没有这些车辆实例，Game 在创建每个实例时用代码连接到自己 |

“运行时生成”并不意味着车辆内部的所有信号都必须用代码连接。当前 `car.tscn` 已保存通知器到 Car 自身的 `screen_exited` 连接，每次实例化都会带上；需要运行时接线的是新车辆到外部 Game 的这条连接。

## 截图中把 body_entered 接到 Car 自己，为什么也可以

这种方式可以使用。截图选择 Car 的 `body_entered`，接收者也是 Car，编辑器在 `car.gd` 中生成 `_on_body_entered(body)`。这是场景内部连接，不需要外部 Game 才能工作；把连接保存进 `car.tscn` 后，后续实例化出来的每辆车都会带上这条内部连接。

| 方式 | 信号来源 | 接收方法 |
| --- | --- | --- |
| Game 中的 `car.connect("body_entered", go_to_title)` | 本次生成的 Car | 当前 Game 的 `go_to_title(body)` |
| 截图中的编辑器连接 | 每辆 Car 自身 | 该 Car 的 `_on_body_entered(body)` |

截图回调里暂时只有 `pass`，表示不执行操作。可以在 `car.gd` 中将这个函数替换为：

```gdscript
func _on_body_entered(body: Node2D) -> void:
	print("Car 收到碰撞：", body)
```

若只需要让车辆自身打印碰撞，这就足够，不必再靠 Game 的连接实现同一件事。不过这个 Car 回调不会自动调用 `Game.go_to_title`；两者属于不同节点，即便方法名称相同，也不是同一个接收者。

也可以把场景切换逻辑直接写在 Car 的回调中，技术上并不禁止。把返回标题、游戏结束等规则放在 Game，是为了让管理器集中决定关卡流程，车辆场景则容易独立复用。这是代码职责的选择，不是信号 API 限制。

如果保留 Game 的连接，又保留截图中的 Car 内部连接，同一次 `body_entered` 会通知两个接收方法。一个信号允许有多个不同接收者；两处都打印时出现两份输出，不代表信号发生了两次。

截图的 `car(*)` 表示场景存在未保存改动。连接本身是场景数据，需要保存 `car.tscn`；只有脚本里存在 `_on_body_entered` 函数，不等于已经保存了调用它的信号连接。也不要再在 `car.gd` 中对同一函数重复执行 `body_entered.connect(_on_body_entered)`。

## 与当前项目对应的最小示例

以下用于说明生成与连接的位置，保留现有 `car_scene` 预加载声明，不与原同名函数并排添加：

```gdscript
func _on_car_timer_timeout() -> void:
	var car := car_scene.instantiate() as Area2D
	var pos_marker := $CarStartPositions.get_children().pick_random() as Marker2D
	car.position = pos_marker.position
	$Objects.add_child(car)
	car.body_entered.connect(go_to_title)

func go_to_title(body: Node2D) -> void:
	if body != $Objects/Player:
		return

	print(body)
	print("游戏结束")
```

创建新实例时接一次即可，不要放进 `_process()` 每帧重复连接，也不要把三种等价写法全部执行。

## 验证步骤

1. 在 `go_to_title` 的判断处设置断点，运行主场景。若先收到边界节点，单步执行应直接返回，继续运行后再观察玩家碰撞。
2. 让玩家与车辆检测区域重叠，预期进入 Game 的 `go_to_title`，参数 `body` 指向玩家。
3. 如需检查某辆车的连接，可在生成后临时查看 `car.body_entered.is_connected(go_to_title)`，预期为 `true`。检查后移除临时输出。
4. 在独立的编辑器练习场景中预先放入 Car 与带接收方法的 Game，通过信号面板选择 Game，验证跨节点连接不要求脚本挂在 Car 上。不要同时保留指向同一 Callable 的代码重复连接。
5. 验证截图方案时，保存 Car 内部连接并在 Car 回调打印独立前缀；在 Game 回调也设置断点或独立前缀。若两条连接都保留，同一个进入事件会分别到达 Car 与 Game；只验证 Car 自身处理时，可在练习副本中暂时移除 Game 的外部连接。

## 参考

- [Godot：Using signals](https://docs.godotengine.org/en/stable/getting_started/step_by_step/signals.html)
- [Godot：Area2D.body_entered](https://docs.godotengine.org/en/stable/classes/class_area2d.html#class-area2d-signal-body-entered)
- [屏幕可见通知与销毁对象](屏幕可见通知与销毁对象.md)
