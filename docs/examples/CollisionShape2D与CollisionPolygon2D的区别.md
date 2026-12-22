# CollisionShape2D 与 CollisionPolygon2D 的区别

- 适用项目：P1_Forgger / Godot 4.x。
- 核对日期：2026-11-29；参考 Godot 4.7 官方文档。
- 相关文件：`GDProjects/P1_Forgger/forgger/scene/player.tscn`、`tree.tscn`、`game.tscn`。
- 验证情况：已核对当前场景文件及官方文档；本次仅补充说明，未修改场景，未执行新的交互测试。

## 核心区别

两者都为父级物理对象或区域提供碰撞几何范围，主要区别是形状的设置方式。

| 对比项 | CollisionShape2D | CollisionPolygon2D |
| --- | --- | --- |
| 如何设置 | 给 `Shape` 属性指定一个 `Shape2D` 资源 | 在二维视图逐点绘制闭合多边形，或设置 `polygon` 顶点数组 |
| 常见形状 | 矩形、圆、胶囊等，也能使用多边形形状资源 | 按顶点定义的自定义多边形，可包含凹陷 |
| 调整方法 | 修改资源的尺寸、半径等参数或拖动控制点 | 移动、增加或删除顶点 |
| 典型用途 | 角色身体、车辆、树干、规则墙壁 | 不规则石头、复杂地形边界、不规则感应区域 |
| 选择原则 | 常规物体优先用简单形状近似 | 简单形状无法合理表达所需轮廓时使用 |

`CollisionShape2D` 并非只能表示矩形；它的图标不代表实际形状。`CollisionPolygon2D` 也不是精度更高的替代品，是否需要贴合图像轮廓应由玩法决定。

参见 [CollisionShape2D](https://docs.godotengine.org/en/4.7/classes/class_collisionshape2d.html)、[CollisionPolygon2D](https://docs.godotengine.org/en/4.7/classes/class_collisionpolygon2d.html)。

## 在当前项目中怎么选

当前 `Player`、`Tree` 以及 `Borders` 下的四面边界均使用 `CollisionShape2D`，形状资源都是 `RectangleShape2D`。

- **玩家**：可以继续使用小矩形，或按操作手感考虑胶囊等简单形状。碰撞范围不需要跟随每一帧动画的外轮廓。
- **树木**：通常只让树干或树根的占地范围挡路；没有必要沿树冠逐个像素描边。
- **地图边界**：当前直线边界用长矩形即可。
- **将来的不规则障碍**：例如有明显凹角的固定岩壁，可在 `StaticBody2D` 下使用 `CollisionPolygon2D` 描出需要阻挡的轮廓。

官方建议动态物体优先采用矩形、圆、胶囊等基本形状，以获得更可靠的行为，通常也有更好的性能。复杂多边形应控制顶点与分解后形状的数量。参见 [二维碰撞形状与性能取舍](https://docs.godotengine.org/en/4.7/tutorials/physics/collision_shapes_2d.html)。

## 最小节点结构

当前树场景的结构就是：

```text
Tree (StaticBody2D)
├── Sprite2D
└── CollisionShape2D      ← Shape 指定 RectangleShape2D
```

如果另建一个不规则岩石学习场景，可以采用：

```text
Rock (StaticBody2D)
├── Sprite2D
└── CollisionPolygon2D   ← 逐点绘制需要阻挡的闭合轮廓
```

两种形状节点都应直接挂在 `StaticBody2D`、`CharacterBody2D`、`RigidBody2D` 或 `Area2D` 等 `CollisionObject2D` 派生节点下面。父节点决定是实体阻挡、物理运动还是区域检测；形状节点负责几何范围。普通 `Node2D` 加上形状节点不会自动成为物理体。

## 多边形内部是否参与碰撞

`CollisionPolygon2D` 的默认 `Build Mode` 为 `Solids`：轮廓及内部都参与碰撞。凹多边形会被分解成若干凸多边形，因此不能把它笼统理解为只能用于静态物体。

`Segments` 模式只保留闭合轮廓的边线，内部为空，生成的是凹多边形线段形状，适合静态边界；不要把这种模式当作移动角色的实心碰撞形状。对普通障碍物先使用默认 `Solids` 即可。

参见 [CollisionPolygon2D 的 BuildMode](https://docs.godotengine.org/en/4.7/classes/class_collisionpolygon2d.html#enum-collisionpolygon2d-buildmode)。

## 手动验证步骤

1. 在当前项目运行 `game.tscn`，开启“调试 → 可见碰撞形状”（Debug → Visible Collision Shapes），观察玩家、树干及边界的实际碰撞范围。
2. 移动玩家接近树干和边界，确认被阻挡的位置符合预期。图片的透明区域或树冠不必都阻挡玩家。
3. 若要比较多边形，在独立的 `StaticBody2D` 示例中加入 `CollisionPolygon2D`，用三个以上不共线的点画一个不自交的闭合轮廓，保持默认 `Solids`，再移动玩家接触其边缘和凹角。

以上为待执行的手动验证步骤；碰撞层、遮罩和玩家移动方法也需要正确设置，才能观察到阻挡效果。相关原理见 [Godot 物理系统与节点选型](Godot物理节点选型.md)。
