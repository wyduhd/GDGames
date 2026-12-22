# 保留暂未使用的 `_process` 回调

- 适用项目：P1_Forgger
- Godot 版本：工程配置标注 Godot 4.7；本例未在编辑器中实际验证
- 相关文件：`GDProjects/P1_Forgger/forgger/scene/game.gd`

## 现象与复现

`_process(delta)` 目前只有 `pass`，GDScript 报 `UNUSED_PARAMETER`：参数 `delta` 没有被使用。

## 原因与设计选择

`_process` 是 Godot 每帧调用的回调，其参数表示距上一帧的时间。暂时保留回调但不用这个参数时，将参数名写成 `_delta`，明确表示有意不使用，可消除这条警告。函数签名仍符合回调要求。

## 最小实例与实现

```gdscript
func _process(_delta: float) -> void:
	pass
```

以后需要按时间推进逻辑时，可把 `_delta` 改回 `delta` 并在函数体中实际使用。若确定近期完全不需要每帧逻辑，删除整个空回调也可以减少每帧空调用。

## 验证结果

已在目标脚本中把参数改为 `_delta`；重新打开或保存脚本使 GDScript 重载后，这条 `UNUSED_PARAMETER` 警告应消失。尚未在 Godot 编辑器中运行验证。
