# LEGION · AI 图像真伪鉴别 UI

> 一个基于 **FastAPI + 原生前端** 的 AI 图像真伪鉴别 Web 界面：上传图片 → 真伪分类（real / synthetic）→ 对 synthetic 图像展示疑似 AI 痕迹掩码（mask）与自然语言解释 → 在原图上叠加红色高亮。  
> 本仓库同时包含一份对「分类正确但解释不可靠」问题的**实证分析报告**：分类 100% 正确并不等于能给出可靠证据。

<p align="center">
  <img src="samples/real/real_toothpaste.jpg" alt="实拍示例" width="30%" />
  <img src="samples/ai-generated/ai_generated_chair.jpg" alt="AI 生成示例" width="30%" />
  <img src="samples/ai-edited/ai_edited_toothpaste.jpg" alt="AI 局部编辑示例" width="30%" />
</p>
<p align="center"><sub>左：实拍 · 中：纯 AI 生成 · 右：AI 局部编辑（作者本人贡献的示例图，已去除 EXIF，见 <a href="samples/README.md">samples/README.md</a>）</sub></p>

## 项目背景与范围

本项目是「人工智能基础」课程大作业的**系统界面与失效分析**部分：

- **系统侧**：基于 LEGION 框架的真伪鉴别能力，做可交互的 Web UI，把分类分数、mask、解释文本、叠加图整合为可保存、可复核的结果。
- **分析侧**：对「分类 100% 正确，但自然语言解释几乎全错」的现象做根因分析与对照实验，比较 LEGION 与通用多模态大模型 Qwen2.5-VL-7B-Instruct 的解释可靠性。

> **重要范围说明**：本仓库只包含 **UI 层**（FastAPI 后端 + 前端 + 测试 + 分析报告 + 示例图）。LEGION 的分类/定位模型、权重、推理脚本与完整训练数据在服务器上，**不在本仓库中**；因此克隆后可以直接启动页面、浏览示例与跑单元测试，但**不能**在没有后端权重与脚本的情况下完成真实推理。详见[快速开始](#快速开始)与[局限](#局限与注意事项)。

## 功能

- **上传与校验**：支持 jpg / jpeg / png / bmp / webp；单文件 ≤ 20 MiB、单次 ≤ 20 张、像素数 ≤ 5000 万；拒绝路径穿越、伪装扩展名与重复文件名。
- **三态推理**：`classification`（整图分类）、`localization`（定位）、`tiled`（先分类，仅 synthetic 再做 2×2 分块定位）。
- **异步推理与状态轮询**：`POST /api/infer` 返回 202；前端轮询 `/api/infer/status`；同一时间只允许一个推理任务。
- **结果可视化**：原图、mask、叠加图、分类标签、置信分数、mask 覆盖率、自然语言解释；结果文件比原图旧时自动隐藏，避免展示旧结论。
- **叠加图缓存**：`ensure_overlay()` 按 mask 的 `>=128` 像素以半透明红色合成，按 mtime 缓存，mask/原图更新后自动重建。
- **可配置**：路径、端口、推理模式、阈值、conda 环境等全部走环境变量；`.env` 已在 `.gitignore` 中。
- **可测试**：5 个单元测试覆盖文件名安全、叠加图、健康检查、上传/推理守卫、解释匹配逻辑；无需 GPU 或模型权重即可运行。

## 系统流程

```text
浏览器                          FastAPI (app.py)                         LEGION 后端（外部）
  │  上传图片 ───────────────▶ /api/upload（大小/格式/像素校验）
  │                              │ 写入 LEGION_INPUT_DIR
  │  开始检测 ───────────────▶ /api/infer（健康检查 + 互斥锁）
  │                              │ conda run → classifier / localization 脚本
  │                              │ 读取 LEGION_OUTPUT_DIR 下的
  │                              │   classification.json / mask.png / explanation.json
  │  轮询状态 ───────────────▶ /api/infer/status
  │  拉取结果 ───────────────▶ /api/results（按 mtime 过滤旧结果 + 合成 overlay）
  │  展示原图 / mask / 叠加图 / 解释
```

## 仓库结构

```text
.
├── app.py                      # FastAPI 应用：配置、上传、推理调度、结果聚合、静态资源
├── static/
│   ├── index.html              # 页面结构
│   ├── style.css               # 样式
│   └── app.js                  # 上传、轮询、结果渲染、英文解释异步翻译
├── tests/
│   ├── conftest.py
│   └── test_app.py             # 5 个无需 GPU 的单元测试
├── samples/                    # 作者本人贡献的 15 张示例图（去 EXIF）+ 说明
├── docs/
│   └── analysis-report.md      # 解释可靠性失效分析报告（匿名化公开版）
├── .env.example                # 配置样例
├── start.sh                    # 可移植启动脚本
├── requirements.txt            # 运行依赖
├── requirements.lock.txt       # 依赖锁定（参考）
└── NOTICE.md                   # 第三方组件与使用声明
```

## 快速开始

### 1. 启动 UI（可无 GPU）

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
source .venv/bin/activate
pip install -r requirements.txt

cp .env.example .env          # 按实际服务器路径修改
bash start.sh                  # 默认 0.0.0.0:8000
```

启动后访问 `http://127.0.0.1:8000`。未配置 LEGION 后端时页面仍可打开，但 `/api/health` 会显示 `inference_available: false` 并列出缺失项；点击「开始检测」会返回 503。

### 2. 接入 LEGION 后端（真实推理所需）

需要准备：

1. **LEGION 根目录**（`LEGION_ROOT`）：包含分类脚本 `scripts/cls/classify_directory.py` 和/或定位脚本 `scripts/loc_exp/infer.sh`。
2. **Conda 环境**（`LEGION_ENV_PREFIX`）：安装 LEGION 推理所需依赖；`LEGION_CONDA_BIN` 指向 conda 可执行文件。
3. **模型权重**：CLIP 模型目录、分类头 checkpoint、LEGION 定位权重目录。
4. **输入/输出目录**：`LEGION_INPUT_DIR` / `LEGION_OUTPUT_DIR`，以及推理日志路径。
5. **GPU**：推理脚本需要可用的 `nvidia-smi` 环境（`/api/health` 会检查）。

这些路径与阈值都在 `.env` 中配置；完整变量见 [.env.example](.env.example)。脚本输出约定：

- `classification.json`：`filename`、`label`（`real` / `synthetic` / `uncertain`）、`score_synthetic` 等；
- `mask.png`：仅 synthetic，白色为疑似 AI 痕迹区域；
- `explanation.json`：仅 synthetic，键为文件名或路径，值为解释文本。

### 3. 运行测试

```bash
pip install -r requirements.txt
pytest -q
```

测试使用 FastAPI TestClient、临时目录与合成图片，不调用 GPU、模型或网络；覆盖：

- 文件名/扩展名校验（路径穿越、非法类型）；
- 叠加图合成与缓存；
- `/api/health` 在无 GPU 时的降级信息；
- 上传去重/伪装图片/推理守卫；
- 结果匹配：只使用与当前图片同名的解释，找不到时返回空，**不会**回退到其他图片的解释。

当前验证环境：Python 3.13.9、FastAPI 0.115.0、Starlette 0.38.6、Pillow 12.3.0；`5 passed`。

## 配置（环境变量）

| 变量 | 说明 |
|---|---|
| `LEGION_UI_HOST` / `LEGION_UI_PORT` | 监听地址/端口（`start.sh` 读取，默认 `0.0.0.0:8000`） |
| `LEGION_ROOT` | LEGION 后端根目录 |
| `LEGION_INPUT_DIR` / `LEGION_OUTPUT_DIR` | 输入图片目录 / 结果目录 |
| `LEGION_UI_INFERENCE_LOG` | 推理日志路径 |
| `LEGION_INFER_MODE` | `classification` / `localization` / `tiled` |
| `LEGION_CONDA_BIN` | conda 可执行文件路径（默认 `/root/miniconda3/bin/conda`） |
| `LEGION_ENV_PREFIX` | LEGION 推理用 conda 环境前缀 |
| `LEGION_CLASSIFIER_SCRIPT` / `MODEL` / `CHECKPOINT` | 分类脚本、CLIP 模型目录、分类头 checkpoint |
| `LEGION_CLASSIFIER_LOW_THRESHOLD` / `HIGH_THRESHOLD` | 分类判定阈值（示例 Demo 均为 0.5619…，换数据后需重新标定） |
| `LEGION_INFER_SCRIPT` / `LEGION_LOCALIZATION_MODEL` | 定位脚本 / 定位权重目录 |
| `LEGION_UI_MAX_UPLOAD_BYTES` / `FILES` / `PIXELS` | 可选上传限制（默认 20 MiB / 20 张 / 5000 万像素） |

## 界面与接口

| 方法 | 路径 | 作用 |
|---|---|---|
| GET | `/api/health` | GPU / 模型 / 推理可用性与缺失项说明 |
| GET | `/api/images` | 列出输入目录图片 |
| POST | `/api/upload` | 上传（multipart，字段 `files`，可多文件） |
| DELETE | `/api/images/{filename}` | 删除指定图片 |
| POST | `/api/infer` | 异步触发推理（202） |
| GET | `/api/infer/status` | idle / running / done / failed |
| GET | `/api/results` | 全部结果 + `overlay_url` + 分类/覆盖率/解释 |
| GET | `/data/original/{filename}` | 原图 |
| GET | `/data/mask/{filename}` | Mask |
| GET | `/data/overlay/{filename}` | 叠加图 |

> 前端 `static/app.js` 会调用 Google 翻译免费接口把英文解释异步翻译为中文；翻译失败时回退原文。该请求会把解释文本发送到 `translate.googleapis.com`，如在内网/隐私场景使用，请移除或替换该逻辑。

## 分析报告：为什么「分类正确」不等于「解释可靠」

完整报告见 [docs/analysis-report.md](docs/analysis-report.md)。核心发现：

| 指标 | 现有系统 LEGION | Qwen2.5-VL-7B-Instruct（零样本对照） |
|---|---|---|
| 测试集分类正确 | 100 / 100（**in-sample**，非泛化） | 26 / 31（仅统计有解释的合成图） |
| 整体解释正确 | 0 / 31 | 26 / 31 |
| 视觉事实正确 | 0 / 31 | 31 / 31 |
| 无幻觉 | 0 / 31 | 31 / 31 |
| 纯 AI 生成图整体正确 | 0 / 16 | 16 / 16 |
| AI 编辑图整体正确 | 0 / 15 | 10 / 15 |

**根因**：

1. **分类是 in-sample**：数据集图片被用于微调分类头；100% 是训练集内结果，不能当作泛化能力。
2. **解释是模板 + 幻觉词**：31/31 条解释命中幻觉关键词，平均每条 13.2 个；大量描述（缺腿、扭曲、文字不可辨）与实际画面不符。
3. **2×2 分块拼接**：每个图块只看局部，产生矛盾、重复与臆测；平均 3.90 个分块、1663 字符。
4. **没有像素级 mask ground truth**：mask 覆盖率中位数仅 4.97%，31/60 低于 5%，无法严格计算 IoU/Dice，也无法监督解释与真实编辑区域对齐。
5. **数据分布捷径**：纯 AI 图多为白底产品/干净人像，实拍图多为复杂室内背景；模型可能学习风格/来源而非 AI 痕迹。

**结论**：分类、定位、解释是不同层次的任务；分类正确不等于能给出可定位、可语言化的证据。通用大模型解释更诚实，但对轻微局部编辑会漏检，说明「会回答」也不等于「有证据」。本项目的价值应落在结构化检测流程、数据组织与失效分析上。

## 公开版相对原始课程版本的改动

- **修复解释错配**：`explanation_text()` 找不到与当前图片匹配的键时，不再回退到 JSON 的第一条解释，而是返回空字符串；对应测试见 `tests/test_app.py`。
- **可移植启动**：`start.sh` 不再写死 `/root/autodl-tmp/LEGION/ui` 与 venv 路径，支持 `LEGION_UI_VENV` / `LEGION_UI_ENV_FILE` / `LEGION_UI_LOG_DIR` / `LEGION_UI_HOST`。
- **conda 路径可配置**：新增 `LEGION_CONDA_BIN`，避免把 `/root/miniconda3/bin/conda` 写死在代码里。
- **新增测试与示例**：补充 5 个单元测试和 15 张去 EXIF 的示例图；分析报告做匿名化处理。
- **未改动模型与推理逻辑**：分类/定位仍由外部 LEGION 后端完成；本仓库不包含权重，也不声称提升模型指标。

## 局限与注意事项

- **不包含后端**：没有 LEGION 权重、推理脚本与 100 张团队测试集；无法仅凭本仓库复现分类/定位/解释结果。公开仓库的示例图仅用于展示三类数据与 UI。
- **分类 100% 为 in-sample**：不能作为泛化性能宣传；原始实验缺少像素级 mask 标注与可靠解释监督。
- **解释为模型生成**：存在模板化与幻觉风险；本仓库的修复只解决「前端错配」，不能修复模型本身的可解释性。
- **无鉴权**：应用没有登录、CSRF、限流或 HTTPS；默认监听 `0.0.0.0`，请勿直接暴露到公网。生产使用需放在反向代理/鉴权之后，并限制上传目录权限。
- **第三方请求**：前端翻译依赖 Google 翻译接口；如不允许外发，请移除该功能。
- **许可**：本仓库未附开源许可证；代码仅供学习、研究与课程展示参考。LEGION、CLIP、Qwen 等第三方组件遵循各自许可，见 [NOTICE.md](NOTICE.md)。

## 团队与致谢

- 课程：人工智能基础（小组大作业）。
- 系统与数据：小组 5 位成员共同完成 LEGION 系统、100 张测试集（实拍 / 纯 AI 生成 / AI 局部编辑）与课程报告；本仓库整理的是其中的 **Web UI 与解释可靠性分析** 部分。
- 本仓库中的公开版代码整理、测试、分析报告匿名化与示例图处理：任鸿睿。
- 感谢 LEGION 框架作者、Qwen2.5-VL 团队与课程助教的支持。第三方组件与引用见 [NOTICE.md](NOTICE.md)。
