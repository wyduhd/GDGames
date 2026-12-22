########## AI设计 #############
extends Node2D

const DemoPlayer = preload("res://examples/timeline_handoff/demo_player.gd")
const BASE_ZOOM: float = 3.6
const CLOSE_ZOOM: float = 4.8
const SEQUENCE_LENGTH: float = 5.0

# These properties are keyed by the scene's editable AnimationPlayer timeline.
@export var sequence_intent: Vector2 = Vector2.ZERO
@export_range(0.0, 1.0) var shot_weight: float = 0.0

var _sequence_rotation: float = 0.0
var _recovering: bool = false
var _has_played: bool = false

@onready var player: DemoPlayer = $World/Player
@onready var camera: Camera2D = $World/Player/Camera2D
@onready var sequence: AnimationPlayer = $Sequence
@onready var stage_label: Label = $HUD/Overlay/BottomPanel/Margin/Details/Stage
@onready var description_label: Label = $HUD/Overlay/BottomPanel/Margin/Details/Description
@onready var progress: ProgressBar = $HUD/Overlay/BottomPanel/Margin/Details/Progress
@onready var replay_button: Button = $HUD/Overlay/Header/Row/Buttons/Replay
@onready var skip_button: Button = $HUD/Overlay/Header/Row/Buttons/Skip
@onready var top_bar: ColorRect = $Letterbox/Top
@onready var bottom_bar: ColorRect = $Letterbox/Bottom


func _ready() -> void:
	# One update order: advance timeline, publish intent, then move the actor.
	sequence.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
	sequence.callback_mode_method = AnimationMixer.ANIMATION_CALLBACK_MODE_METHOD_IMMEDIATE
	sequence.animation_finished.connect(_on_sequence_finished)
	replay_button.pressed.connect(play_sequence)
	skip_button.pressed.connect(skip_sequence)
	camera.reset_smoothing()
	play_sequence()
	_apply_camera_and_bars()
	_refresh_hud()


func _physics_process(delta: float) -> void:
	if sequence.is_playing():
		sequence.advance(delta)
	elif _recovering:
		shot_weight = move_toward(shot_weight, 0.0, delta * 2.5)
		if is_zero_approx(shot_weight):
			_recovering = false
	player.sequence_direction = sequence_intent.rotated(_sequence_rotation)
	_apply_camera_and_bars()
	_refresh_hud()


func _unhandled_key_input(event: InputEvent) -> void:
	if event is not InputEventKey or not event.pressed or event.echo:
		return
	if event.physical_keycode == KEY_R:
		play_sequence()
		get_viewport().set_input_as_handled()
	elif event.physical_keycode == KEY_SPACE:
		skip_sequence()
		get_viewport().set_input_as_handled()


func play_sequence() -> void:
	if sequence.is_playing() or _recovering:
		return
	# Replays start from the current position. Pick a direction toward open space.
	var heading: Vector2 = Vector2.UP
	if _has_played:
		heading = -player.position.normalized()
		if heading.length_squared() < 0.5:
			heading = Vector2.UP
	_sequence_rotation = Vector2.UP.angle_to(heading)
	_has_played = true
	player.begin_sequence()
	sequence.play(&"cinematic")
	sequence.advance(0.0)
	player.sequence_direction = sequence_intent.rotated(_sequence_rotation)


func release_control() -> void:
	player.release_control()


func skip_sequence() -> void:
	if not sequence.is_playing():
		return
	# Stop scheduling events, keep the current shot, then ease back to gameplay.
	sequence.stop(true)
	release_control()
	_recovering = shot_weight > 0.0


func _on_sequence_finished(animation_name: StringName) -> void:
	if animation_name == &"cinematic":
		release_control()
		shot_weight = 0.0


func _apply_camera_and_bars() -> void:
	camera.zoom = Vector2.ONE * lerpf(BASE_ZOOM, CLOSE_ZOOM, shot_weight)
	camera.offset = Vector2(0.0, -12.0).rotated(_sequence_rotation) * shot_weight
	top_bar.offset_bottom = 27.0 * shot_weight
	bottom_bar.offset_top = -27.0 * shot_weight


func _refresh_hud() -> void:
	var playing: bool = sequence.is_playing()
	replay_button.disabled = playing or _recovering
	skip_button.disabled = not playing
	progress.value = sequence.current_animation_position if playing else SEQUENCE_LENGTH
	if player.sequence_active:
		stage_label.text = "01  /  剧情演出"
		stage_label.modulate = Color("ffd69c")
		description_label.text = "主角自动走向街口，镜头缓慢靠近。试着一直按住方向键，等待接管。"
	elif playing or _recovering:
		stage_label.text = "02  /  现在就能操作"
		stage_label.modulate = Color("87efc3")
		description_label.text = "控制权已交还，镜头仍在收尾。保持移动，感受动作与画面的连续。"
	else:
		stage_label.text = "03  /  自由探索"
		stage_label.modulate = Color("87efc3")
		description_label.text = "试着贴近箱子或地图边缘。按 R 从当前位置重播，空格可随时跳过演出。"
########## AI结束 #############
