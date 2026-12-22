# 为什么设置 velocity 再调用 move_and_slide 就能产生碰撞

- 适用项目：P1_Forgger。
- 记录日期：2026-11-21；工程版本声明为 Godot 4.7。
- 相关文件：`GDProjects/P1_Forgger/forgger/scene/player.gd`、`player.tscn`、`tree.tscn`、`game.tscn`。
- 验证情况：已核对当前文件和官方文档；未运行交互验证，文末为待执行步骤。

## 当前代码与场景条件

玩家脚本继承 `CharacterBody2D`，在 `_physics_process` 中执行：

```gdscript
direction = Input.get_vector("left", "right", "up", "down")
velocity = direction * speed
move_and_slide()
```

当前 `speed = 100`。场景中的玩家和树分别具有以下配置：

```text
Player (CharacterBody2D)
├── Sprite2D
├── Camera2D
└── CollisionShape2D       ← 8 × 9 的矩形，局部位置 (0, -0.5)

Tree (StaticBody2D)
├── Sprite2D
└── CollisionShape2D       ← 12 × 8 的矩形，局部位置 (0, 10)
```

`game.tscn` 已实例化两者。当前相关场景没有覆盖 Layer 和 Mask，它们使用默认值：均属于第 1 层，也检测第 1 层，允许检测到彼此。

## 两行代码分别做什么

`velocity` 是从 `CharacterBody2D` 继承的内置属性，`move_and_slide()` 是它的内置方法。这里相当于设置当前角色的 `self.velocity`，再调用当前角色的 `self.move_and_slide()`。

### 1. velocity = direction * speed：设置期望速度

按住右键时，`direction = Vector2(1, 0)`，因此 `velocity = Vector2(100, 0)`，意思是期望每秒向右移动 100 像素。这一行本身不会移动节点，也不会产生碰撞阻挡。

`velocity` 是引擎移动方法会读取的属性；如果改为给另一个普通变量赋值，如 `my_velocity = direction * speed`，引擎不会自动使用那个变量，需要再把值交给 `velocity`。

### 2. move_and_slide()：执行带碰撞处理的移动

可以将其内部工作概念化为：

```text
读取自身的 velocity
→ 使用当前物理帧时长计算本次运动
→ 用角色的碰撞形状检测沿途物理体
→ 按碰撞结果限制移动，并处理沿接触面的滑动
→ 更新角色位置、velocity 和碰撞信息
```

无障碍时，100 像素/秒在每秒 60 个物理帧下，约对应每帧移动 1.67 像素。有树挡住时，实际位移会受碰撞限制，不能简单理解为总能走完这个距离。正面顶住障碍时被挡住；斜向运动时，是否以及如何沿边滑动，还受运动模式等属性影响。

这不是必须先穿进树里再弹回。引擎在移动过程中处理形状碰撞，并保留碰撞余量，视觉上形成阻挡和滑动效果。

`move_and_slide()` 自动使用时间步长，所以给 `velocity` 赋速度时不乘 `delta`。即使函数形参写为 `_delta`，引擎内部依然能取得物理步长。

## 为什么代码里没写 Tree，也能撞到树

角色和树加入同一个场景使用的物理世界后，引擎已掌握物理体的位置、碰撞形状、层和遮罩。移动方法会依据这些数据查询可能接触的对象，不需要手写 `if 碰到了Tree` 才能阻挡。

树不需要自己的逐帧脚本来阻挡玩家。`StaticBody2D` 与有效形状定义固定障碍，玩家调用带碰撞处理的移动 API 即可与它交互。图片只负责显示，实际阻挡位置由碰撞形状决定。

直接写 `position += direction * speed * delta` 则是直接改变坐标，不会执行 `move_and_slide()` 的沿途碰撞和滑动处理。移除 `move_and_slide()` 而只保留速度赋值时，角色也不会自动移动。

## 最小验证步骤

1. 运行主场景，开启 Debug → Visible Collision Shapes，确认玩家矩形和树干矩形的位置。
2. 按键让玩家走向树干，预期受阻；注意树冠图片边缘并非实际阻挡范围。
3. 在编辑器临时禁用树的碰撞形状，重新运行，预期该树不再阻挡；随后恢复。
4. 可在玩家现有 `move_and_slide()` 后临时加入以下片段，观察发生滑动碰撞时返回的对象。保留原来的移动调用，不再额外调用第二次：

```gdscript
for i in range(get_slide_collision_count()):
	var hit := get_slide_collision(i)
	print("碰到：", hit.get_collider().name)
```

预期撞树时输出该树实例的名称。持续顶住时可能连续多帧输出，这不是仅触发一次的“进入”事件。

当前玩家使用默认 `MOTION_MODE_GROUNDED`；本项目为俯视玩法，可在 Inspector 将 Motion Mode 设为 Floating，让接触面统一按墙面处理。本文只说明选择，没有修改工程配置。

## 参考

- [Godot：CharacterBody2D，velocity 与 move_and_slide](https://docs.godotengine.org/en/stable/classes/class_characterbody2d.html)
- [Godot：Using CharacterBody2D/3D](https://docs.godotengine.org/en/stable/tutorials/physics/using_character_body_2d.html)
- [Godot：CollisionObject2D，碰撞层与遮罩](https://docs.godotengine.org/en/stable/classes/class_collisionobject2d.html)
