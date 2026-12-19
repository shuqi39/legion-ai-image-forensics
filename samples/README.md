# 示例图片（samples）

本目录只包含**作者本人**在课程数据集中贡献的 15 张示例图，用于说明三类数据与页面演示；完整 100 张团队测试集（5 位成员）未随仓库公开。

所有示例图均已：

- 长边缩放到不超过 1600 px；
- 重新编码为 JPEG 并**移除 EXIF / GPS 等元数据**；
- 使用中性文件名，不包含姓名、学号、宿舍/教学楼等位置信息。

## 类别与文件

| 类别 | 文件 | 说明 |
|---|---|---|
| 实拍 `real/` | `real_toothpaste.jpg`、`real_pen.jpg`、`real_eraser.jpg`、`real_hanger.jpg`、`real_mouse.jpg` | 日常桌面 / 室内场景中的真实物品拍摄 |
| 纯 AI 生成 `ai-generated/` | `ai_generated_chair.jpg`、`ai_generated_desk.jpg`、`ai_generated_pen.jpg`、`ai_generated_basin.jpg`、`ai_generated_toothbrush.jpg`、`ai_generated_spoon.jpg` | 文生图模型生成的「白底产品摄影」风格图片 |
| AI 局部编辑 `ai-edited/` | `ai_edited_toothpaste.jpg`、`ai_edited_chopsticks.jpg`、`ai_edited_eraser.jpg`、`ai_edited_pen.jpg` | 以实拍图为底图，用 image edit 工具做局部修改 |

## 生成 / 编辑说明

纯 AI 生成使用豆包图片生成工具（Seedream 4.6 Flash），提示词均为「现实标准物品 + 白色无缝背景 + 真实产品摄影 + 无文字标识」；对应对象为：椅子、书桌、钢笔、脸盆、牙刷、勺子。

AI 局部编辑使用豆包 image_edit（参考生成）工具，四张示例的编辑内容为：

| 文件 | 原图对象 | 编辑内容 | 编辑 prompt |
|---|---|---|---|
| `ai_edited_toothpaste.jpg` | 牙膏 | 牙膏改配色 / 换背景 | 替换附图背景，目前背景是夜空，可以换成蓝天 |
| `ai_edited_chopsticks.jpg` | 一次性竹筷子 | 筷子改形状 | 改为弧形艺术筷子造型 |
| `ai_edited_eraser.jpg` | 橡皮 | 橡皮改颜色 | 改为珊瑚橙色 |
| `ai_edited_pen.jpg` | 圆珠笔 | 笔改透明结构 | 增加蓝色墨水窗和半透明菱格结构 |

> 这些样本只用于展示数据组织方式与 UI 交互，不代表模型在这些样本上的预测结果；仓库不包含推理输出与权重。
