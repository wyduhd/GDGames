extends CharacterBody2D

var direction:Vector2 = Vector2(1,0)
var speed:int = 200

func _physics_process(_delta: float) -> void:
	direction = Input.get_vector("left","right","up","down")  # get_vector接受左右上下四个向量输入
	velocity = direction * speed  # 去掉原来的position，改用velocity接受方向和速度
	animation()
	move_and_slide()  # 用move_and_slide函数，默认参数就是volocity，才能触发物理属性的执行
	
	if Input.is_action_just_pressed("confirm"):
		print("something")
		
func animation():
	if direction:
		$AnimatedSprite2D.flip_h = direction.x > 0 # 三目运算，和下方三目运算一样
		#$AnimatedSprite2D.flip_h = false if direction.x <0 else true # 三目运算，效果和下方的if else一致
		#if direction.x < 0:
			#$AnimatedSprite2D.flip_h = false
		#else:
			#$AnimatedSprite2D.flip_h = true
		if direction.x != 0:
			$AnimatedSprite2D.animation = 'left'
		else :
			$AnimatedSprite2D.animation = 'up' if direction.y < 0 else 'down'
	else:
		$AnimatedSprite2D.frame = 0
