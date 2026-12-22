# 实例解答索引

这里收录开发中遇到、值得复用的 Godot 问题。新增实例时，按 [开发规范](../DEVELOPMENT_GUIDE.md) 建立独立 Markdown 文件，并在本页增加主题链接、适用项目和一句话结论。

| 主题 | 适用项目 | 结论 |
| --- | --- | --- |
| [保留暂未使用的 `_process` 回调](保留暂未使用的_process回调.md) | P1_Forgger | 暂时不用 `delta` 时将参数名改为 `_delta`。 |
| [delta 为什么能让移动速度不受帧率影响](delta为什么能让移动不受帧率影响.md) | P1_Forgger / Godot 4.x | 每秒速度乘本次时间步长得到位移；自行累计位置时乘 delta，move_and_slide 内部已处理时间步长。 |
| [角色移动控制方法](角色移动控制方法.md) | P1_Forgger | 记录当前八方向移动流程，并比较按键轮询、格子移动和点击移动。 |
| [新建脚本不生成默认回调](新建脚本不生成默认回调.md) | P1_Forgger / 通用 | 创建脚本时取消勾选“模板”，仅保留继承声明。 |
| [Godot 物理系统与节点选型](Godot物理节点选型.md) | P1_Forgger / Godot 4.x | 按检测、阻挡、运动控制和受力模拟选择 Area、StaticBody、CharacterBody、RigidBody 或 AnimatableBody。 |
| [碰撞层 Layer 和 Mask 怎么配](碰撞层Layer与Mask.md) | P1_Forgger / Godot 4.7 | 为了让车发现玩家，车的 Mask 要包含玩家的 Layer。用车辆、树和终点区分重叠信号与移动阻挡。 |
| [CollisionShape2D 与 CollisionPolygon2D 的区别](CollisionShape2D与CollisionPolygon2D的区别.md) | P1_Forgger / Godot 4.x | 常规物体优先使用简单 Shape2D 资源，需要自定义不规则轮廓时绘制碰撞多边形。 |
| [为什么 move_and_slide 能产生碰撞](move_and_slide为何产生碰撞.md) | P1_Forgger / Godot 4.x | velocity 设置期望速度，move_and_slide 根据场景中的形状和碰撞配置执行移动、检测与滑动响应。 |
| [velocity 未声明错误](velocity未声明错误.md) | P1_Forgger / Godot 4.x | velocity 是 CharacterBody2D 的继承属性；报未声明时先核对实际报错脚本的继承类型、拼写及作用域。 |
| [add_child 与 add_sibling 的区别](add_child与add_sibling的区别.md) | P1_Forgger / Godot 4.x | `$Objects.add_child(car)` 添加到 Objects 内部；`add_sibling` 添加到 Objects 的父节点下。 |
| [get_children 与 get_child 的区别](get_children与get_child的区别.md) | P1_Forgger / Godot 4.x | get_child 按索引返回一个直接子节点；get_children 返回全部直接子节点组成的数组。 |
| [Marker2D 的作用与车辆生成点](Marker2D的作用与车辆生成点.md) | P1_Forgger / Godot 4.x | Marker2D 提供编辑器可见的位置参考；脚本读取标记来生成车辆，并注意坐标空间与初始化顺序。 |
| [屏幕可见通知与销毁对象](屏幕可见通知与销毁对象.md) | P1_Forgger / Godot 4.x | 比较每车通知器、每车 Timer 和统一 Timer 的车辆清理方式，并说明性能取舍与验证方法。 |
| [动态车辆的信号为什么在 Game 中连接](动态车辆信号为什么在Game中连接.md) | P1_Forgger / Godot 4.x | Game 创建车辆后，把每个实例的 body_entered 接到自身方法；信号来源与接收者可以是不同节点。 |
| [动画切换与角色移动的区别](动画切换与角色移动的区别.md) | P1_Forgger / Godot 4.x | left 选择侧身动画，flip_h 区分左右朝向；位移由 velocity 和 move_and_slide 完成。 |
| [每次运行时角色默认朝下](运行时角色默认朝下.md) | P1_Forgger / Godot 4.x | 将 AnimatedSprite2D 的当前动画和自动播放动画都设为 down。 |
| [关闭脚本与删除脚本的区别](关闭脚本与删除脚本的区别.md) | P1_Forgger / Godot 4.x | 脚本列表用于关闭编辑页，解除挂载在节点上操作，删除文件在文件系统面板操作。 |
| [信号连接弹窗出现同名重复项](信号连接弹窗出现同名重复项.md) | P1_Forgger / Godot 4.7 | 撤销记录保留的旧 Timer 可能与新节点显示为相同连接；结合保存内容和实际触发次数判断。 |
| [时间线与 Gameplay 无缝衔接](时间线与Gameplay无缝衔接.md) | P1_Forgger / Godot 4.x | 用 AnimationPlayer 编排过场，复用角色物理移动与相机，通过连续状态和明确控制权完成交接。 |
| [实时过场制作管线与 3D 动作衔接](实时过场制作管线与3D动作衔接.md) | P1_Forgger 的时间线学习 / Godot 4.x 三维扩展 | 将外部动作资产、角色动画图、演出时间线和运行时导演连接起来，处理站位、根运动及 Gameplay 交接。 |
