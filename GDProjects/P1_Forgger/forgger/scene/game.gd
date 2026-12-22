extends Node2D

var car_scene:PackedScene = preload("res://scene/car.tscn") # 定义预加载car场景

func _on_area_finish_body_entered(body: Node2D) -> void:
	print(body)
	print('玩家已进入')
	


func _on_car_timer_timeout() -> void:
	# 1. 创建一辆车。
	var car = car_scene.instantiate() as Area2D

	# 2. 从六个标记中随机选择一个。
	var pos_marker = $CarStartPositions.get_children().pick_random() as Marker2D

	# 3. 将标记的位置复制给车辆。
	car.position = pos_marker.position

	# 4. 把车辆加入场景。
	$Objects.add_child(car)
	
	car.connect("body_entered",go_to_title)  # 绑定car的一个信号，满足信号时调用函数
	
func go_to_title(body: Node2D) -> void:
	if body != $Objects/Player:
		return

	print(body)
	print("游戏结束")
