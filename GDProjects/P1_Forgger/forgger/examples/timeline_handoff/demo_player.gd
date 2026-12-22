########## AI设计 #############
extends CharacterBody2D

const MOVE_SPEED: float = 76.0
const ACCELERATION: float = 500.0

var sequence_active: bool = false
var sequence_direction: Vector2 = Vector2.ZERO

@onready var sprite: AnimatedSprite2D = $AnimatedSprite2D


func _physics_process(delta: float) -> void:
	var intent: Vector2 = sequence_direction
	if not sequence_active:
		intent = Input.get_vector("left", "right", "up", "down")
	velocity = velocity.move_toward(intent.limit_length(1.0) * MOVE_SPEED, ACCELERATION * delta)
	move_and_slide()
	_update_animation(get_real_velocity())


func begin_sequence() -> void:
	sequence_direction = velocity / MOVE_SPEED
	sequence_active = true


func release_control() -> void:
	# Keep velocity and animation phase when control returns to the player.
	sequence_active = false


func _update_animation(movement: Vector2) -> void:
	if movement.length_squared() < 1.0:
		sprite.pause()
		sprite.set_frame_and_progress(0, 0.0)
		return

	var next_animation: StringName = &"up" if movement.y < 0.0 else &"down"
	if absf(movement.x) > absf(movement.y):
		next_animation = &"left"
		sprite.flip_h = movement.x > 0.0
	else:
		sprite.flip_h = false

	if sprite.animation != next_animation:
		var previous_frame: int = sprite.frame
		var previous_progress: float = sprite.frame_progress
		sprite.play(next_animation)
		sprite.set_frame_and_progress(previous_frame, previous_progress)
	elif not sprite.is_playing():
		sprite.play()
	sprite.speed_scale = clampf(movement.length() / 42.0, 0.65, 1.8)
########## AI结束 #############
