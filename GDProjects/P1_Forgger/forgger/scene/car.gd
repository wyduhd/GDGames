extends Area2D

#var direcation = Vector2.LEFT  # 定义一个向左的向量
var direcation:Vector2 = Vector2.LEFT  # 定义一个向左的向量
var speed = 120  # 定义一个车辆的速度

func _ready() -> void:
	if position.x < 0:
		$Sprite2D.flip_h = true  # 设置小车水平翻
		direcation = Vector2.RIGHT

func _process(delta: float) -> void:
	position += direcation * speed * delta


func _on_visible_on_screen_notifier_2d_screen_exited() -> void:
	queue_free()  # 销毁当前实例
