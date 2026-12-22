# 时间线与 Gameplay 无缝衔接

- 适用项目：P1_Forgger，以及 Godot 4.x 的实时过场。
- 工程声明版本：`project.godot` 标记为 4.7；本文核对 Godot 官方 stable 文档，未在本机运行验证。
- 相关文件：`GDProjects/P1_Forgger/forgger/scene/player.gd`、`player.tscn`、`game.tscn`。
- 本次仅保存设计和示例，不修改工程脚本与场景。下方是需要手动接入的代码，不是已存在的工程功能。

## 目标与原因

目标是“玩家正在移动 → 镜头推进、角色按剧情行动 → 玩家重新接管”，交接时没有角色瞬移、速度归零或镜头跳动。

推荐使用 `AnimationPlayer` 编排时间线，用独立导演脚本管理控制权。复杂骨骼动作再配合 `AnimationTree` 混合。时间线负责什么时候发生，角色控制器负责怎么移动、碰撞和显示动作。

无缝衔接需要保持几个状态连续：

| 状态 | 交接规则 |
| --- | --- |
| 世界与角色 | 复用当前世界中的 Player 实例，保持位置、朝向及游戏状态。 |
| 位移 | 同一个物理移动函数持续工作；同一时刻只有一个系统决定移动意图。 |
| 速度 | 交接时保留当前速度，向新的目标速度过渡。 |
| 动作 | 尽量延续当前动作；骨骼动画可交叉混合，像素帧动画需要匹配朝向和帧相位。 |
| 镜头 | 继续使用当前相机或连续的相机绑定；位置、缩放与跟随偏移不能突然变。 |
| 时间与资源 | 游戏世界按设计继续模拟，镜头涉及的资源提前准备。 |

只给动画设置混合时间，不能自动解决控制权、角色坐标和相机的交接。

## Godot 节点分工

- `AnimationPlayer`：属性轨道、音频轨道、方法调用轨道和其他 AnimationPlayer 的播放轨道，可组成一段过场时间线。
- 导演脚本：开始过场、阻止重复触发、交还控制、跳过和异常退出时清理状态。
- `AnimationTree`：角色动画的状态机、混合与分层。若它接管某个 AnimationPlayer，运行时通过 AnimationTree 控制该组动画，不要再同时调用那个 AnimationPlayer 的 `play()` 驱动同一组动画。
- 角色控制器：输入或剧情意图 → 速度 → `move_and_slide()` → 动作表现。

当前项目是 `AnimatedSprite2D` 的逐帧动画。不要期待加一个 AnimationTree 就能把两张像素贴图自动变成连续的中间姿势；目前优先解决位移、镜头和动画播放相位的连续性。

## 当前工程的最小实例

示例效果：启动后角色向上走一小段，相机缓慢放大，再恢复原缩放；在镜头结束前交还玩家控制。它用于演示交接机制，不保证角色走到固定坐标。

### 1. 增加节点

在现有 `game.tscn` 中增加导演与 AnimationPlayer，其余节点保留：

```text
Game
├── Player                     # 现有实例，CharacterBody2D
│   ├── Camera2D               # 现有相机，zoom 为 (4, 4)
│   ├── CollisionShape2D
│   └── AnimatedSprite2D
└── CutsceneDirector           # 新增 Node，挂导演脚本
    └── Sequence               # 新增 AnimationPlayer
```

把 `Sequence.root_node` 设为 `../..`，让轨道路径从 `Game` 开始解析。下面表格中的路径以此为前提。

### 2. 给现有角色增加移动意图接口

这是对现有 `player.gd` 的局部修改：添加以下变量，替换原 `_physics_process()`，添加两个控制权函数；保留原来的 `direction`、`speed` 和 `animation()`。不要同时保留两个 `_physics_process()`。

```gdscript
@export var sequence_direction: Vector2 = Vector2.ZERO
var sequence_active: bool = false
var acceleration: float = 1200.0

func _physics_process(delta: float) -> void:
	var intent: Vector2 = sequence_direction
	if not sequence_active:
		intent = Input.get_vector("left", "right", "up", "down")

	# 两种控制来源共用速度、碰撞和动画，不在交接时清零速度。
	var target_velocity: Vector2 = intent.limit_length(1.0) * speed
	velocity = velocity.move_toward(target_velocity, acceleration * delta)
	direction = velocity.normalized() if velocity.length_squared() > 1.0 else Vector2.ZERO
	animation()
	move_and_slide()

	if not sequence_active and Input.is_action_just_pressed("confirm"):
		print("something")

func begin_sequence() -> void:
	sequence_direction = velocity / float(speed)
	sequence_active = true

func end_sequence() -> void:
	sequence_active = false
	sequence_direction = Vector2.ZERO
```

这里沿用当前 `speed = 200`，要求 `speed > 0`。1200 像素/秒² 是示例加速度，从静止到满速约 0.17 秒；这也会让平时操作有加减速，应按手感调整。若平时需要立即响应，可以仅在交接窗口内使用速度过渡。

时间线修改的是 `sequence_direction`，不要同时给 Player 的 `position`、`global_position` 或 `velocity` 加轨道，否则会出现多个系统争夺位移。因本例继续用 `move_and_slide()`，角色仍会受墙壁阻挡。

### 3. 在 Sequence 中编辑 intro 动画

新建名为 `intro`、长度 2 秒、关闭循环的动画：

| 轨道 | 关键帧 | 设置与作用 |
| --- | --- | --- |
| 属性：`Player:sequence_direction` | 0 秒 `(0, -0.5)`；1.3 秒 `(0, -0.5)` | 连续更新，目标速度为向上 100 像素/秒。 |
| 属性：`Player/Camera2D:zoom` | 0 秒 `(4, 4)`；0.4 秒 `(4.4, 4.4)`；2 秒 `(4, 4)` | 连续更新，插值；更大的 zoom 表示画面放大。 |
| 方法调用：`CutsceneDirector` | 1.3 秒调用 `release_player()` | 角色提前恢复操作，镜头继续完成剩余过渡。 |

相机目前已经挂在 Player 下，并开启位置平滑；本例只编排缩放，不改变相机绑定。`position_smoothing_enabled` 处理位置跟随，本例的缩放过渡由 zoom 轨道完成。

关键时刻通过方法轨道调用函数，无须写一串固定时长的 Timer。方法轨道在编辑器预览时不会执行，必须运行场景验证控制权。

### 4. 导演脚本

新建 `res://scene/cutscene_director.gd` 并挂到新增的 `CutsceneDirector`。这是一份完整的 AI 设计脚本，因此包含文件首尾标记：

```gdscript
########## AI设计 #############
extends Node

@onready var player = $"../Player"
@onready var sequence: AnimationPlayer = $Sequence

func _ready() -> void:
	sequence.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_PHYSICS
	sequence.animation_finished.connect(_on_animation_finished)
	play_intro()

func play_intro() -> void:
	if sequence.is_playing():
		return
	player.begin_sequence()
	sequence.play(&"intro")
	sequence.advance(0.0)

func release_player() -> void:
	player.end_sequence()

func _on_animation_finished(animation_name: StringName) -> void:
	if animation_name == &"intro":
		release_player()
########## AI结束 #############
```

`advance(0.0)` 让起始关键帧立即生效。物理回调使方向轨道和角色移动使用相同的物理时间步；它不是完整的帧顺序保证。将来若需要严格保证“先计算时间线、再执行角色移动”，应明确安排处理优先级，或由统一的物理更新入口手动推进时间线。

1.3 秒的交还函数与结束回调都可调用 `end_sequence()`；该函数是幂等的，重复设置不会重复触发奖励等游戏事件。正常播放会在 1.3 秒交还操作，结束回调用于兜底。循环动画不会发出 `animation_finished`，所以 intro 必须关闭循环。

这个演示没有实现跳过按钮。实际增加跳过、死亡中断或外部停止时，要显式调用公共清理函数：交还控制、停止仍占用属性的轨道，并恢复或平滑返回相机状态。不要只依靠 `await animation_finished` 或把动画 `seek()` 到末尾：跳转可能跳过方法事件，`seek()` 到末尾也不会发出完成信号。清理函数应区分“交还控制”与“发放奖励”等只能执行一次的玩法结果。

## 从任意 Gameplay 状态进入过场

本例从开场的相机缩放 `(4, 4)` 开始。若在任意时刻触发，应从当前状态开始过渡：

- 记录当前相机缩放与偏移，用当前值作为过渡起点；硬编码的首帧会在状态不同时造成跳变。
- 角色使用当前位置作为相对路径的起点，或先自动行走到演出站位；不要直接套用某个固定世界坐标的首帧。
- 若剧情要求到达固定点再说话，等待“实际抵达”的玩法事件；碰撞可能让角色无法按预计时间抵达。定义超时、替代路线或取消演出策略。
- 需要特殊动作时，让角色的动画控制层进入相应状态，并在交还时匹配姿势、朝向和动作相位。
- 相机轨道结束时保持接下来跟随逻辑所需的缩放、偏移与绑定关系。若必须换相机，先匹配当前画面再连续移动。

“无感”往往还需要一个设计上的交接窗口：角色最后几步已经允许玩家输入，而镜头和音效继续收尾。本例 1.3–2 秒就是这个窗口。若两个控制来源都要部分生效，可以只对移动意图做权重过渡，仍保留唯一的位移执行者；反向输入的手感需要单独调校。

## 验证步骤与当前验证状态

当前仅核对工程结构与官方 API 文档；本机命令路径中未发现 Godot 可执行文件，未进行场景运行和手感验证。接入示例后执行以下检查：

1. 运行 `game.tscn`：角色自动向上移动，相机放大后回到 `(4, 4)`；不重新创建 Player。
2. 一直按住上键：1.3 秒交接时角色继续前进，没有位置跳变、速度清零或行走帧重置。
3. 不按方向键：交接后角色短距离减速停止；按反方向键时平滑转向。确认这种缓动符合预期手感。
4. 让角色贴墙开始演出：角色不能穿墙。此时固定时长不再保证固定终点，这是本例预期限制。
5. 观察 1.3–2 秒：角色已经可控，相机仍能完成缩放收尾，2 秒后不跳回另一个缩放。
6. 加入跳过和中断功能后，分别在开头、中间、交接后中断；确认角色能恢复操作、相机不残留演出状态、奖励不重复结算。

## 官方参考

- [AnimationPlayer](https://docs.godotengine.org/en/stable/classes/class_animationplayer.html)：时间线播放、立即推进和 seek 行为。
- [Animation Track types](https://docs.godotengine.org/en/stable/tutorials/animation/animation_track_types.html)：属性、方法、音频及动画播放轨道；方法轨道的编辑器预览限制。
- [AnimationMixer](https://docs.godotengine.org/en/stable/classes/class_animationmixer.html)：物理处理回调和动画完成信号。
- [Using AnimationTree](https://docs.godotengine.org/en/stable/tutorials/animation/animation_tree.html)：动画混合、状态机与根运动。
- [AnimationTree](https://docs.godotengine.org/en/stable/classes/class_animationtree.html)：接管 AnimationPlayer 后的播放控制规则。
- [AnimatedSprite2D](https://docs.godotengine.org/en/stable/classes/class_animatedsprite2d.html)：逐帧动画、帧索引与播放相位。
