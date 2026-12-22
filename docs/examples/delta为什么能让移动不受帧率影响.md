# delta 为什么能让移动速度不受帧率影响

- 适用项目：P1_Forgger / Godot 4.x；当前工程声明为 Godot 4.7。
- 相关文件：`GDProjects/P1_Forgger/forgger/scene/car.gd`、`player.gd`。
- 验证情况：已核对项目代码和官方文档；车辆位移与玩家速度两个片段均通过本机 Godot 4.7 的 `--headless --check-only` 语法检查。本文是原理与替换示例，未修改实际游戏脚本，未运行不同帧率下的交互验证。

## delta 表示什么

`_process(delta)` 每个处理帧调用一次。`delta` 是引擎传入的本次时间步长，单位为秒，通常可理解为距上次调用经过了多久。

在默认时间缩放、帧率稳定时：

| 帧率 | 每帧平均经过的时间，也就是 delta |
| --- | --- |
| 30 FPS | 1 / 30 秒，约 0.033333 秒 |
| 60 FPS | 1 / 60 秒，约 0.016667 秒 |
| 120 FPS | 1 / 120 秒，约 0.008333 秒 |

帧率越低，每次调用之间经过的时间通常越长；帧率越高，时间越短。实际运行时每帧耗时会波动，因此应使用引擎本次传入的 `delta`，不要自己把它固定写成 `1.0 / 60.0`，也不要用统计得到的平均 FPS 代替它。

## 不乘 delta：按帧数决定距离

当前车辆的代码是：

```gdscript
var speed = 2

func _process(delta: float) -> void:
	position += direcation * speed
```

`direcation` 沿用现有脚本的变量拼写，其值为长度为 1 的左右方向向量。当前每次调用都会移动 2 个坐标单位，所以 `speed` 的实际单位是“像素/帧”，不是“像素/秒”。这里的像素指 2D 坐标单位；相机缩放后，屏幕上显示的物理像素距离可以不同。

| 帧率 | 每帧移动 | 一秒内的调用次数 | 一秒总距离 |
| --- | --- | --- | --- |
| 30 FPS | 2 像素 | 30 次 | 60 像素 |
| 60 FPS | 2 像素 | 60 次 | 120 像素 |
| 120 FPS | 2 像素 | 120 次 | 240 像素 |

设备越快、调用越多，一秒内走得越远。这是把移动距离与帧数绑定的结果。

## 乘上 delta：用速度乘本次经过的时间

匀速移动遵循：

```text
距离 = 速度 × 时间
本次位移 = 每秒速度 × delta
单位：像素/秒 × 秒 = 像素
```

把速度定义为每秒 120 像素，则不同帧率下：

| 帧率 | delta（秒） | 每帧位移 | 一秒总距离 |
| --- | --- | --- | --- |
| 30 FPS | 1 / 30 | 120 × 1 / 30 = 4 像素 | 4 × 30 = 120 像素 |
| 60 FPS | 1 / 60 | 120 × 1 / 60 = 2 像素 | 2 × 60 = 120 像素 |
| 120 FPS | 1 / 120 | 120 × 1 / 120 = 1 像素 | 1 × 120 = 120 像素 |

低帧率下每次走远一点，高帧率下每次走近一点；相同时间内的总距离就相同。改变的是每次更新的位移，设定的每秒速度始终是 120。

帧间隔不均匀也成立。例如三次时间步长分别为 0.01、0.03、0.06 秒，总计 0.1 秒：

```text
三次位移 = 120 × 0.01 + 120 × 0.03 + 120 × 0.06
         = 1.2 + 3.6 + 7.2
         = 12 像素
         = 120 × 0.1
```

对于方向和速度不变的移动，总位移是 `方向 × 速度 × 所有 delta 的总和`。把同一段时间分成多少帧不再决定最终距离；决定距离的是累计经过的游戏时间。

## 当前车辆应该怎么写

在 `car.gd` 中替换原 `speed` 声明与 `_process()`，保留现有的方向初始化、图片翻转和离屏清理：

```gdscript
var speed: float = 120.0  # 像素/秒

func _process(delta: float) -> void:
	position += direcation * speed * delta
```

不能只把 `* delta` 加到原来的 `speed = 2` 后面，然后期待原来的速度：这样会把含义改成每秒 2 像素。若以原来 60 FPS 时的效果为基准，应将 `2 像素/帧 × 60 帧/秒` 换成 `120 像素/秒`。原来其他帧率下的效果本来就不同，因此必须选定一个参考效果。

此处保留 `_process()` 是为了只说明现有车辆的时间计算。若整理参与物理检测的车辆运动，应结合物理帧决定回调位置；直接修改 `Area2D.position` 不提供 `CharacterBody2D.move_and_slide()` 的阻挡和滑动响应。

## 玩家为什么不用给 velocity 再乘 delta

当前 `player.gd` 使用 `CharacterBody2D`，已在 `_physics_process()` 中设置速度并调用 `move_and_slide()`。保留动画等其他逻辑时，移动核心是：

```gdscript
func _physics_process(_delta: float) -> void:
	direction = Input.get_vector("left", "right", "up", "down")
	velocity = direction * speed
	move_and_slide()
```

`velocity` 接收的单位是像素/秒。`move_and_slide()` 已在内部根据物理时间步长计算本次运动，所以不用在赋值时乘 `delta`。若写成 `velocity = direction * speed * delta`，就把应传入的速度提前变成了位移；引擎内部还会继续按时间步长计算，结果会不正确。`_delta` 的前导下划线只表示脚本不直接使用这个参数，不影响引擎内部读取时间步长。

| 代码用途 | 正确的时间处理 |
| --- | --- |
| 自己累计位置 | `position += velocity * delta` |
| 给 CharacterBody2D 设定速度 | `velocity = direction * speed`，再调用 `move_and_slide()` |
| 根据加速度累计速度 | `velocity += acceleration * delta` |
| 根据角速度累计旋转 | `rotation += angular_speed * delta` |

判断依据是单位：需要把“每秒变化率”换成本次变化量时，乘本次经过的秒数。并非每个出现速度变量的地方都要乘。

## _process 与 _physics_process 的 delta

`_process(delta)` 的调用频率随画面帧率变化。`_physics_process(delta)` 按物理节拍运行，默认每秒 60 次，默认时间缩放下步长通常为 `1 / 60` 秒。一个画面帧中可能安排零次、一次或多次物理更新。

即使使用固定物理节拍，自己计算位移时仍应使用其 `delta`，让速度单位保持为“每秒”，也便于调整物理更新频率和时间缩放。不要把画面 FPS 与物理更新频率混为一谈；测试 `_physics_process()` 时，仅改变画面 FPS 并不会同步改变物理节拍。

## 作用范围与限制

- `delta` 让匀速位移按经过的时间累计，不会提高 FPS。30 FPS 时每次移动 4 像素，仍比 120 FPS 时每次移动 1 像素更容易看出跳动。
- 低帧率下大步长可能影响碰撞和输入响应；加速度、转向等离散计算也可能产生步长相关误差。不能由匀速公式推导出所有模拟结果都完全与帧率无关。
- `delta` 跟随游戏时间，受 `Engine.time_scale` 等引擎时间机制影响。严重卡顿时也不能把它当作精确的现实时间计时器；测量真实耗时应使用 `Time.get_ticks_msec()` 或 `Time.get_ticks_usec()`。
- 如果移动方向向量长度大于 1，实际速度也会相应增大；乘 `delta` 不会替你归一化方向。当前车辆使用的左右单位向量没有这个问题。

## 验证步骤与结果

1. 在独立的临时场景中放一张车辆图片，使用相同方向与速度的移动片段，不添加离屏销毁、碰撞响应或移动相机，避免测试过程中车辆被销毁或被阻挡。
2. 临时在 `_ready()` 中设置 `Engine.max_fps = 30`，再分别改成 60、120。它设置的是帧率上限，不保证设备能达到目标帧率；高档位达不到时选择设备能够稳定达到的数值。默认保持 `Engine.time_scale = 1.0`。
3. 使用 `_process(delta)` 累计时间 `elapsed += delta`，并记录起点。当累计时间达到约 2 秒时，只输出一次 `elapsed` 和相对起点的位移。最后一帧可能使累计时间略超 2 秒，应与 `120 × elapsed` 比较，而非要求恰好 240 像素。
4. 乘 `delta` 的方案在各档帧率下都应满足 `移动距离 / elapsed ≈ 120`；不乘的原方案则约为 `2 × 实际 FPS`。避免每帧打印，因为日志本身会干扰帧率。
5. 最后恢复临时设置。以上运行步骤尚未在编辑器中交互验证；文中的数值为匀速公式计算结果，不是性能测量结果。

## 参考

- [Godot：Idle and Physics Processing](https://docs.godotengine.org/en/stable/tutorials/scripting/idle_and_physics_processing.html)
- [Godot：CharacterBody2D.velocity](https://docs.godotengine.org/en/stable/classes/class_characterbody2d.html#class-characterbody2d-property-velocity)
- [Godot：CharacterBody2D.move_and_slide](https://docs.godotengine.org/en/stable/classes/class_characterbody2d.html#class-characterbody2d-method-move-and-slide)
- [Godot：Node.get_process_delta_time](https://docs.godotengine.org/en/stable/classes/class_node.html#class-node-method-get-process-delta-time)
- [Godot：Engine.time_scale](https://docs.godotengine.org/en/stable/classes/class_engine.html#class-engine-property-time-scale)
