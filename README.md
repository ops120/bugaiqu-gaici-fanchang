# bugaiqu-gaici-fanchang · 不改曲改词翻唱工作台

**原曲不改旋律、不改伴奏，改歌词，用原唱/授权音色重新唱出来。**

> GitHub 仓库名：`bugaiqu-gaici-fanchang`　｜　中文项目名：不改曲改词翻唱工作台

基于 [Song of Theseus](https://github.com/Huddle-Up-Forge/song-of-theseus) 修改的中文改词翻唱本地工作台，歌声合成后端为 [YingMusic-Singer-Plus](https://github.com/ASLP-lab/YingMusic-Singer-Plus)。

[![License: AGPL-3.0-only](https://img.shields.io/badge/license-AGPL--3.0--only-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.11-3776AB.svg)](https://www.python.org/)
[![Backend](https://img.shields.io/badge/backend-YingMusic--Singer--Plus-8A2BE2.svg)](https://github.com/ASLP-lab/YingMusic-Singer-Plus)

---

## ✨ 功能特性

### 原有能力
- **人声/伴奏分离**：htdemucs 分离原曲为原唱人声与伴奏 stem
- **逐句改词**：按时间轴逐行编辑歌词，支持手动调整每句起止时间
- **逐句试听**：改一句、试听一句，对比原唱与重唱效果
- **原唱音色参考**：默认以每句原唱片段作为旋律与音色参考，也可从歌手库选择音色
- **整曲渲染**：修改后的句子重新合成人声，未改行保留原唱，混回原伴奏
- **LRC / Whisper**：支持上传/粘贴带时间戳 LRC，或用本地 Whisper large-v3 起草歌词
- **MIDI 填词**：支持上传 MIDI，按旋律填词生成歌声
- **后处理**：人声音量统一（LUFS）、降噪、伴奏音量调节与重新混音

### 本项目新增/增强
- **一键取干声**：歌手管理支持上传带伴奏歌曲后一键提取干净干声（audio-separator + BS-RoFormer，Vocals SDR 12.9），提取结果自动设为歌手参考音频，可继续自动识别歌词
- **参考音频自动切割选段**：超过 20 秒的参考音频会自动切成约 6 秒片段（每段 3–20 秒），可在歌手管理中试听并选择需要的片段
- **批量改唱 · 一键导入歌词**：粘贴 TXT/纯文本歌词或导入 `.txt` / `.lrc` 文件（自动去除时间戳），一次填入全部句子；支持“仅导入歌词”或“导入并批量改唱”
- **导出改词 LRC**：一键导出修改后的全部歌词（保留原句起唱时间戳）
- **GPU 利用率显示**：左侧「本地引擎」卡片实时显示 GPU 利用率（`nvidia-smi`）
- **界面字号优化**：整体放大字体（最小 14px、正文 16px），左侧栏加宽，提升可读性
- **超长句自动截断**：自动处理因 LRC 时间戳间隔/间奏导致的超长句（按人声活跃区间裁剪，最大 30 秒），避免“超过 45 秒”任务失败
- **失败任务断点复用**：已完成且时长匹配的分句缓存自动复用，失败或修改少量歌词后重试只重跑缺失/变更句子
- **国内源部署支持**：模型可从 ModelScope 获取，依赖走清华 PyPI / npmmirror，适合国内云容器环境

---

## 🧩 与上游项目的关系

本仓库是 [Huddle-Up-Forge/song-of-theseus](https://github.com/Huddle-Up-Forge/song-of-theseus) 的**修改版**：

- 当前歌声后端：[ASLP-lab/YingMusic-Singer-Plus](https://github.com/ASLP-lab/YingMusic-Singer-Plus)（固定 commit `baa409c2e7e5e775f09b4e92a220808f4827d2cc`）
- 本仓库新增/修改的文件：
  - `frontend/src/App.tsx`：批量改唱弹窗、导出改词 LRC、GPU 利用率行
  - `frontend/src/styles.css`：字号放大、批量弹窗样式
  - `frontend/src/types.ts`：Health 类型新增 `gpu_util_percent`
  - `server.py`：`/api/health` GPU 利用率、生成任务复用已完成分句、超长句规整调用
  - `workflow.py`：`normalize_long_segments` 超长句自动截断
- 其余上游能力与界面逻辑保持不变。

---

## 🛠 技术栈

| 层 | 技术 |
|---|---|
| 前端 | React 19 + Vite 6 + TypeScript |
| 后端 | Python 3.11 + FastAPI + Uvicorn + SQLite 队列 |
| 歌声合成 | YingMusic-Singer-Plus |
| 人声分离 | htdemucs（Demucs） |
| 歌词识别 | faster-whisper large-v3 |
| 音频处理 | ffmpeg、soundfile、librosa、torchaudio |
| 运行方式 | 普通 Linux 容器 / 云 GPU 实例内直接运行（无需 Docker） |

---

## 💻 环境要求

| 项目 | 要求 |
|---|---|
| GPU | NVIDIA 显卡，建议显存 **≥16GB**（24GB 更稳）；已在 RTX 3090 24GB 验证 |
| CUDA/驱动 | 驱动支持 CUDA 12.2 及以上，容器内 PyTorch 2.4.0 + CUDA 12.1.1 可直接运行 |
| Python | 3.11（内置 PyTorch 2.4.0 + torchaudio 2.4.0+cu121 的镜像即可） |
| Node.js | 22 LTS（用于构建前端，系统源较旧时可从 npmmirror 下载） |
| 系统工具 | `ffmpeg`、`espeak-ng`、`libespeak-ng1` |
| 磁盘 | 建议 ≥40GB（模型约 6GB + Python 依赖 + 音频产物） |

---

## ✅ 已实战验证的部署方式（非 Docker，确认可用）

以下方案已在云 GPU 容器内**实际验证通过**（不是估算）：

- 环境：NVIDIA RTX 3090 24GB、驱动 535.183.06（CUDA 12.2）、Ubuntu 22.04 容器、Python 3.11 + PyTorch 2.4.0+cu121
- 方式：**不使用 Docker**，容器内直接运行本仓库源码 + 固定 commit 的 YingMusic-Singer-Plus 源码 + 本地 venv
- 验证结果：官方样例 MP3 上传 → 人声/伴奏分离 → 3 句改词 → 单句试听 → 32 步整首生成 → 混音成最终 WAV 全部成功
- 同时验证：批量改词、导出改词 LRC、GPU 利用率显示、超长句自动截断、失败重试复用 37 句缓存

完整实战步骤、命令、模型国内地址、踩坑与验证产物见：
**[`docs/PRACTICED_DEPLOYMENT_CN.md`](docs/PRACTICED_DEPLOYMENT_CN.md)**

> 下方“快速开始”就是这套已验证流程的整理版；Docker 部分沿用上游官方方案，见后文说明。

---

## 🚀 快速开始

### 1. 获取代码

```bash
git clone https://github.com/ops120/bugaiqu-gaici-fanchang.git
cd bugaiqu-gaici-fanchang
```

> 上游仓库：<https://github.com/Huddle-Up-Forge/song-of-theseus>

### 2. 准备目录

```bash
export APP_ROOT=/path/to/bugaiqu-gaici-fanchang
export DATA_ROOT=/data                      # 建议独立数据盘/大目录
export MODEL_ROOT="$DATA_ROOT/models"
export YING_ROOT="$DATA_ROOT/YingMusic-Singer-Plus"

mkdir -p "$MODEL_ROOT/YingMusic-Singer-Plus" \
         "$MODEL_ROOT/faster-whisper-large-v3" \
         "$MODEL_ROOT/torch/hub/checkpoints" \
         "$DATA_ROOT/song-data" "$DATA_ROOT/logs"
```

### 3. 准备 YingMusic-Singer-Plus 源码

固定 commit：`baa409c2e7e5e775f09b4e92a220808f4827d2cc`

```bash
git clone https://github.com/ASLP-lab/YingMusic-Singer-Plus.git "$YING_ROOT"
cd "$YING_ROOT"
git checkout baa409c2e7e5e775f09b4e92a220808f4827d2cc
```

> 官方样例音频位于 `examples/hf_space/lyric_edit/SingEdit_ZH_01.wav`。

### 4. 下载模型（国内 ModelScope 源）

| 模型 | 国内地址 | 放置位置 |
|---|---|---|
| YingMusic-Singer-Plus | <https://www.modelscope.cn/models/ASLP-lab/YingMusic-Singer-Plus> | `$MODEL_ROOT/YingMusic-Singer-Plus/model.safetensors`、`config.json` |
| faster-whisper large-v3 | <https://www.modelscope.cn/models/Systran/faster-whisper-large-v3> | `$MODEL_ROOT/faster-whisper-large-v3/` 下 5 个文件：`model.bin`、`config.json`、`preprocessor_config.json`、`tokenizer.json`、`vocabulary.json` |
| htdemucs 检查点 | `https://dl.fbaipublicfiles.com/demucs/hybrid_transformer/955717e8-8726e21a.th` | `$MODEL_ROOT/torch/hub/checkpoints/955717e8-8726e21a.th` |

示例下载命令：

```bash
cd "$MODEL_ROOT/YingMusic-Singer-Plus"
for f in config.json model.safetensors; do
  curl -L --retry 3 -C - -o "$f" \
    "https://www.modelscope.cn/models/ASLP-lab/YingMusic-Singer-Plus/resolve/master/$f"
done

cd "$MODEL_ROOT/faster-whisper-large-v3"
for f in config.json preprocessor_config.json tokenizer.json vocabulary.json model.bin; do
  curl -L --retry 3 -C - -o "$f" \
    "https://www.modelscope.cn/models/Systran/faster-whisper-large-v3/resolve/master/$f"
done

curl -L --retry 3 -C - -o "$MODEL_ROOT/torch/hub/checkpoints/955717e8-8726e21a.th" \
  "https://dl.fbaipublicfiles.com/demucs/hybrid_transformer/955717e8-8726e21a.th"
```

文件大小参考：
- `model.safetensors`：2,910,134,776 字节
- `model.bin`：3,087,284,237 字节
- `955717e8-8726e21a.th`：84,141,911 字节

> 也可以用 `/api/setup/models/{id}/upload` 或页面设置页手动上传模型文件。

### 4.1 可选：一键取干声模型（BS-RoFormer）

歌手管理里的「一键取干声」使用 [python-audio-separator](https://github.com/nomadkaraoke/python-audio-separator) + 当前 vocals SDR 最高的 BS-RoFormer 模型：

```bash
pip --python "$DATA_ROOT/venv/bin/python" install -i https://pypi.tuna.tsinghua.edu.cn/simple --no-deps audio-separator==0.49.1
pip --python "$DATA_ROOT/venv/bin/python" install -i https://pypi.tuna.tsinghua.edu.cn/simple \
  -r requirements-vocal-extractor.txt

# 关键：audio-separator 需要 rotary-embedding-torch<0.7；
# 若保留 0.8.x，BS-RoFormer 会把干声输出成静音（Whisper 随后会误识别成 "you Thank you." 之类）

mkdir -p "$MODEL_ROOT/audio-separator"
# 国内 hf-mirror 下载（约 610MB）
curl -L --retry 3 -C - -o "$MODEL_ROOT/audio-separator/model_bs_roformer_ep_317_sdr_12.9755.ckpt" \
  "https://hf-mirror.com/1Mohammad/model_bs_roformer/resolve/main/model_bs_roformer_ep_317_sdr_12.9755.ckpt"
```

> 模型配置 yaml 与 `download_checks.json` 已内置在仓库 `resources/audio-separator/`，程序首次取干声时会自动复制到模型目录，无需访问 GitHub。

### 5. 安装 Python 依赖

如果容器的 Python 缺少 `ensurepip`，推荐这样建环境（复用系统自带 torch 2.4.0+cu121）：

```bash
python3 -m venv --without-pip --system-site-packages "$DATA_ROOT/venv"
```

创建约束文件 `$DATA_ROOT/constraints.txt`，防止依赖升级 torch：

```text
torch==2.4.0
torchaudio==2.4.0
torchvision==0.19.0
numpy==2.1.2
```

安装依赖（国内源）：

```bash
pip --python "$DATA_ROOT/venv/bin/python" install \
  -i https://pypi.tuna.tsinghua.edu.cn/simple \
  -r requirements-docker.txt -c "$DATA_ROOT/constraints.txt"

# Song of Theseus 推理还需要 dac/audiotools
pip --python "$DATA_ROOT/venv/bin/python" install \
  -i https://pypi.tuna.tsinghua.edu.cn/simple \
  "descript-audio-codec==1.0.0" "descript-audiotools==0.7.2"
```

> `requirements-docker.txt` 的依赖较全；若想精简可只安装推理所需（FastAPI/Uvicorn、demucs、faster-whisper、librosa、soundfile、transformers、x-transformers、ema-pytorch、vector-quantize-pytorch、alias-free-torch、torchdiffeq、torchsde、rotary-embedding-torch、hydra-core、omegaconf、pypinyin、cn2an、jieba、phonemizer、LangSegment、py3langid、inflect、safetensors、tokenizers 等）。

系统依赖与前端构建：

```bash
apt-get update -qq
apt-get install -y -qq ffmpeg espeak-ng libespeak-ng1

# Node 22（国内 npmmirror）
cd /tmp
curl -L -C - -o node.tar.xz https://npmmirror.com/mirrors/node/v22.17.0/node-v22.17.0-linux-x64.tar.xz
tar xf node.tar.xz -C /opt
export PATH=/opt/node-v22.17.0-linux-x64/bin:$PATH

cd "$APP_ROOT/frontend"
npm ci --registry=https://registry.npmmirror.com
npm run build
```

### 6. 启动

创建启动脚本 `$DATA_ROOT/start.sh`：

```bash
#!/bin/bash
export PATH="$DATA_ROOT/venv/bin:/opt/node-v22.17.0-linux-x64/bin:$PATH"
export PYTHONPATH="$YING_ROOT:$APP_ROOT"
export YINGSTUDIO_HOST=0.0.0.0
export YINGSTUDIO_PORT=23253
export YINGSTUDIO_DATA_ROOT="$DATA_ROOT/song-data"
export YINGSTUDIO_MODEL_ROOT="$MODEL_ROOT"
export YINGMUSIC_PLUS_ROOT="$YING_ROOT"
export TORCH_HOME="$MODEL_ROOT/torch"
export HF_HOME="$DATA_ROOT/hf-cache"
export HF_HUB_CACHE="$DATA_ROOT/hf-cache/hub"
export HF_HUB_DISABLE_TELEMETRY=1
export PYTHONUTF8=1
export PYTHONIOENCODING=utf-8

# 关键：必须从 YingMusic 根目录启动，代码使用了 ./src/... 相对路径
cd "$YING_ROOT"
exec "$DATA_ROOT/venv/bin/python" "$APP_ROOT/app.py"
```

```bash
chmod +x "$DATA_ROOT/start.sh"
nohup "$DATA_ROOT/start.sh" > "$DATA_ROOT/logs/app.log" 2>&1 &
curl -s http://127.0.0.1:23253/api/health
```

返回示例：

```json
{
  "online": true,
  "singing_model": "YingMusic-Singer-Plus",
  "device": "cuda",
  "gpu_name": "NVIDIA GeForce RTX 3090",
  "gpu_free_gib": 15.4,
  "gpu_total_gib": 23.69,
  "gpu_util_percent": 0,
  "queued_tasks": 0,
  "running_tasks": 0
}
```

### 7. 访问界面

本地/远程通过 SSH 隧道访问：

```bash
ssh -p <SSH端口> -L 23253:127.0.0.1:23253 root@<主机IP>
# 浏览器打开 http://127.0.0.1:23253
```

> 不要把没有认证的应用直接暴露到公网。

---

## 🐳 Docker 部署（采用上游官方 Docker 方案）

**Docker 方案沿用上游原始 `Dockerfile` 与 `deploy/` 脚本，仅做了一处必要兼容修正**：将容器启动目录改为 `/opt/YingMusic-Singer-Plus`、启动命令改为 `python /app/app.py`（否则 YingMusic 的 `./src/.../vocab.json` 相对路径会加载失败）。本仓库的新增功能都在源码中，构建镜像时会自动包含。

- 适用：Linux + NVIDIA GPU + Docker + NVIDIA Container Toolkit；需要支持 **CUDA 12.8.1** 的驱动（Linux 建议 ≥570）
- 如果你的驱动最高只有 CUDA 12.2（例如 535 驱动），**不能**用这个 Docker 方案，请使用上文「已实战验证的部署方式（非 Docker）」在容器内直接运行
- 启动（在仓库根目录）：

```bash
# Linux / macOS（Docker + NVIDIA Container Toolkit）
./deploy/deploy.sh

# 或手动执行
docker compose -f deploy/compose.yaml build
docker compose -f deploy/compose.yaml up -d

# Windows：双击 deploy\deploy.bat
```

访问：`http://localhost:23253`。

- 数据目录默认是 `deploy/data/`（挂载到容器 `/data`），可用环境变量 `SONG_OF_THESEUS_DATA` 指定
- 模型放到数据目录下（与直接部署结构一致，国内建议 ModelScope 下载）：

```text
<数据目录>/models/
  YingMusic-Singer-Plus/{model.safetensors,config.json}
  faster-whisper-large-v3/{model.bin,config.json,preprocessor_config.json,tokenizer.json,vocabulary.json}
  torch/hub/checkpoints/955717e8-8726e21a.th
```

- 上游 Docker 详细说明见 [`deploy/README.md`](deploy/README.md)
- ⚠️ **Docker 方案未实测**：当前环境没有 Docker，未执行过 `docker build` / `docker compose up`，因此不能确认镜像可构建或可运行；只做了静态核对（依赖未变、代码可编译、启动目录已修正）。已实际验证的是上文非 Docker 容器内直接部署方案。

---

## 🎯 使用流程

1. **新建逐句改唱**：上传音频（WAV / MP3 / FLAC / OGG，2 秒–10 分钟，≤300MB）。
2. 上传 LRC 或粘贴带时间戳歌词；没有 LRC 时勾选 **Whisper 自动识别**，识别后人工校对。
3. 等待人声/伴奏分离完成。
4. 逐句编辑“改写歌词”，点 **替换试听** 对比原唱与该句重唱。
5. 想一次改完多句：
   - 点击 **批量改唱 · 导入歌词**；
   - 粘贴每行一句的歌词，或导入 `.txt` / `.lrc` 文件；
   - 选择 **仅导入歌词** 或 **导入并批量改唱**。
6. 点击生成（32 步等）得到“改词人声版”，再点 **合成到伴奏** 得到最终成品。
7. 可点击 **导出原词 LRC** 或 **导出改词 LRC** 保存时间轴歌词。

### 时间戳注意

- LRC 每句结束时间由下一句开始时间决定；如果中间有长间奏/尾奏，某句可能异常长。
- 本项目会自动对 ≥30 秒的句子按人声活跃区间裁剪，但准备前仍建议检查 LRC 时间戳。

---

## 🔌 API 概览

| Method | Path | 说明 |
|---|---|---|
| GET | `/api/health` | 服务状态、GPU 名称/显存/利用率、任务队列 |
| GET | `/api/workspaces` | 工作区列表 |
| POST | `/api/projects` | 上传音频/LRC 创建工程 |
| GET | `/api/projects/{id}` | 工程详情（含句段、歌词、任务） |
| PUT | `/api/projects/{id}/lines` | 更新歌词行（增删/时间/改词） |
| PUT | `/api/projects/{id}/draft` | 保存歌词草稿 |
| POST | `/api/projects/{id}/preview` | 单句重唱试听 |
| POST | `/api/projects/{id}/generate` | 生成改词人声版（支持断点复用缓存） |
| POST | `/api/projects/{id}/vocal-draft/mix` | 人声与伴奏合成最终成品 |
| GET | `/api/projects/{id}/assets/{asset}` | 获取 `original`/`vocals`/`accompaniment`/`edited-vocals`/`final` |
| GET | `/api/jobs/{id}` | 查询任务状态（终态：`succeeded`/`failed`/`canceled`） |

---

## ❓ 常见问题

**Q：启动后首次推理报找不到 `./src/YingMusicSinger/utils/f5_tts/g2p/g2p/vocab.json`？**  
A：启动脚本必须 `cd` 到 YingMusic-Singer-Plus 根目录再执行 `python app.py`。

**Q：任务失败后为什么要全部重跑？**  
A：已修复。生成接口会按句复用最近已完成且歌词/步数/移调/时长匹配的分句缓存，仅重跑缺失或变化句；全部命中时直接进入最终混音。

**Q：报“第 N 句超过 45 秒”？**  
A：新版本会自动裁剪超长句（最大 30 秒）；仍异常时请在界面把该句结束时间改到实际句尾，或在 LRC 中拆分。

**Q：生成几分钟后失败？**  
A：先看任务错误信息与 `logs/app.log`；常见为显存不足、模型路径不对或 LRC 时间异常。已生成的正确分句会被缓存，下一次重试会复用。

**Q：不想用模型自动下载？**  
A：把模型文件手动放到上文对应路径即可，系统检测到文件齐全会自动标记 ready，不联网下载。

---

## 📁 目录结构

```text
.
├── app.py                  # 应用入口
├── server.py               # FastAPI 路由、任务队列、GPU 状态、断点复用
├── workflow.py             # 分离/转写/改词重唱/超长句截断/混音
├── model_assets.py         # 模型路径检查与下载管理
├── frontend/               # React + Vite 前端
│   └── src/App.tsx         # 界面、批量改唱、导出改词 LRC、GPU 卡片
├── deploy/                 # 上游 Docker 部署脚本（可选）
├── docs/                   # 上游文档
├── requirements.txt
├── requirements-docker.txt
├── LICENSE                 # AGPL-3.0-only
└── LICENSES/STABILITY_AI_COMMUNITY_LICENSE.txt
```

---

## 📄 许可证与致谢

- 本仓库应用代码基于 **Song of Theseus**：AGPL-3.0-only
  - 上游：<https://github.com/Huddle-Up-Forge/song-of-theseus>
- 歌声合成后端：**YingMusic-Singer-Plus**：CC BY 4.0（部分 VAE/推理代码适用 Stability AI Community License）
  - 上游：<https://github.com/ASLP-lab/YingMusic-Singer-Plus>
- 人声分离：htdemucs / Demucs
- 歌词识别：faster-whisper
- 其他组件许可详见 `THIRD_PARTY_NOTICES.md` 与 `LICENSES/`

> 本项目与上游版权方无隶属关系；分发或修改请遵守 AGPL-3.0 与各模型许可条款。

## ⚠️ 免责声明与合规提醒

- 仅可上传你本人创作、已获授权或可合法使用的音乐、伴奏、歌词与音色素材；
- 使用他人原唱音色、翻唱、改词并公开传播可能涉及著作权与声音权益侵权；
- 公开发布内容请按平台要求标注 AI 生成信息；
- 本项目仅供学习与技术研究使用，使用者对输入素材与输出内容承担全部责任。
