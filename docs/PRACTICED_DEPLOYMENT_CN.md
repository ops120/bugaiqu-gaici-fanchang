# Song of Theseus 完整落地方案（SSH → 部署 → 功能定制 → 测试完成）

> 状态：**已在本轮云容器环境实际执行并验证通过**（2026-12-20）。  
> 适用目标：原歌曲不改旋律、改词重唱、尽量保留原伴奏与本人音色。  
> 本文所有命令都来自已执行并验证的实际流程；密码等敏感值一律用占位符表示，真实值只保存在本机 `云GPU_SSH部署方案/.env`，不进入 Git。

---

## 1. 最终成果一览

| 项目 | 结果 |
|---|---|
| 云容器 | RTX 3090 24GB、驱动 535.183.06（最高 CUDA 12.2）、Ubuntu 22.04、8 核 EPYC、64GB 内存、数据盘 100GB 挂 `/hy-tmp` |
| 容器内镜像环境 | PyTorch **2.4.0+cu121**、torchaudio 2.4.0+cu121、Python 3.11.10；**不需要换 CUDA、不需要 Docker** |
| 应用 | Song of Theseus（YingMusic-Singer-Plus 后端）直接跑在容器内，端口 `23253` |
| 模型 | YingMusic-Singer-Plus（2.91GB）、Whisper large-v3 faster-whisper（3.09GB）、htdemucs（84MB）全部就位 |
| 入口 | 本机通过 SSH 隧道访问 `http://127.0.0.1:23253` |
| 测试通过 | 官方样例 `SingEdit_ZH_01`：MP3 上传 → 分离 → 3 句改词 → 单句试听 → 32 步整首 → 最终混音全部成功 |
| 定制功能 | 字体放大、批量改唱/一键导入歌词、导出改词 LRC、GPU 利用率显示、超长句自动截断、失败后复用已完成分句 |
| 本地产物 | `云GPU_SSH部署方案/outputs_official_test/`（原曲、原人声、伴奏、改词人声、成品） |
| 本地代码仓库 | `云GPU_SSH部署方案/SongOfTheseus-src`，提交 `d0d7a72`、`0c33f58`、`02c5ca2` |

---

## 2. 准备 SSH 访问

### 2.1 保存连接信息（仅本机保存，禁止提交 Git）

在工作目录 `云GPU_SSH部署方案/` 下创建 `.env`，格式：

```text
ssh -p <SSH端口> root@<云主机地址> <SSH密码>
```

说明：`.env` 仅保存在本机 `云GPU_SSH部署方案/` 目录中（该目录本身不是 Git 仓库，代码仓库 `.gitignore` 同样排除 `.env`）；本文档不包含真实密码。

### 2.2 连接助手（本地 Python + paramiko）

本方案使用两个本地脚本避免在命令行暴露密码：

- `云GPU_SSH部署方案/run_ssh.py`：读取 `.env` 连接并执行远程 shell 命令  
  用法：`PYTHONIOENCODING=utf-8 python run_ssh.py '<远程命令>'`
- `云GPU_SSH部署方案/upload.py`：通过 SFTP 上传本地文件到远程  
  用法（Git Bash 下防路径转换）：`MSYS_NO_PATHCONV=1 PYTHONIOENCODING=utf-8 python upload.py <本地路径> <远程绝对路径>`

> Git Bash 注意：以 `/` 开头的参数会被 MSYS 转成 `D:/Program Files/Git/...`；远程目标路径前加 `MSYS_NO_PATHCONV=1`，本地 Windows 路径用 `cygpath -w`。

---

## 3. 阶段 0：到机体检（先验证，不通过就立即停机止损）

```bash
hostname; uname -a; cat /etc/os-release | head -3
nvidia-smi
python3 --version
python3 -c "import torch; print(torch.__version__, torch.version.cuda, torch.cuda.is_available()); print(torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'NO GPU')"
python3 -c "import torchaudio; print(torchaudio.__version__)"
df -h /hy-tmp; test -w /hy-tmp && echo writable
ffmpeg -version | head -1
node -v; npm -v
```

本次实测结果：RTX 3090 24GB、CUDA available=True、torch 2.4.0+cu121、torchaudio 2.4.0+cu121、`/hy-tmp` 100G 可写；ffmpeg 缺失、系统 Node 为旧版 v14.17.0（后续安装）。

---

## 4. 目录规划（全部大文件放 `/hy-tmp`）

```text
/hy-tmp/
  venv/                      # Python 环境（复用系统 torch；--system-site-packages）
  song-of-theseus/           # Song of Theseus 源码（来自本地部署包 source/）
  YingMusic-Singer-Plus/     # 固定 commit baa409c... 源码（含 examples 官方样例）
  models/
    YingMusic-Singer-Plus/{model.safetensors,config.json}
    faster-whisper-large-v3/{model.bin,config.json,preprocessor_config.json,tokenizer.json,vocabulary.json}
    torch/hub/checkpoints/955717e8-8726e21a.th
  projects/                  # 测试歌曲/中间文件
  outputs/                   # 成品；及时下载回本机
  logs/                      # 各步骤日志
  cache/                     # 缓存与压缩包
```

---

## 5. 阶段 1：上传代码与安装系统工具

1. 上传本地已下载的官方部署包 `方案_SongOfTheseus/song-of-theseus-deploy.zip` 到 `/hy-tmp/bundle/`，解压并把 `source/*` 复制到 `/hy-tmp/song-of-theseus/`。
2. 安装系统工具（容器 apt 源为华为云，可用）：

```bash
apt-get update -qq
apt-get install -y -qq ffmpeg espeak-ng libespeak-ng1
ffmpeg -version | head -1
espeak-ng --version | head -1
```

3. 安装 Node 22（npmmirror 下载，系统自带 v14 不满足 Vite 6）：

```bash
cd /hy-tmp
curl -L -C - -o node.tar.xz https://npmmirror.com/mirrors/node/v22.17.0/node-v22.17.0-linux-x64.tar.xz
tar xf node.tar.xz
export PATH=/hy-tmp/node-v22.17.0-linux-x64/bin:$PATH
node -v   # v22.17.0
```

> 本次容器直连 npmmirror 很慢（约 200KB/s）且首次 90s 超时；用 `curl -C -` 断点续传完成。

---

## 6. 阶段 2：准备 YingMusic 源码

Song of Theseus 依赖固定 commit 的 YingMusic-Singer-Plus 源码。本次服务器直连 GitHub 超时/SSL 断连，因此改为本地下载后上传：

- 本地获取固定 commit `baa409c2e7e5e775f09b4e92a220808f4827d2cc` 源码；
- 打包需要的 `src/`、`LICENSE`、`LICENSE-STABILITY`、`README.md`、`examples/hf_space/lyric_edit/SingEdit_ZH_01.wav`、`SingEdit_EN_01.wav`；
- SFTP 上传到 `/hy-tmp/cache/ying_needed.tar.gz` 后解压到 `/hy-tmp/YingMusic-Singer-Plus/`。

最终目录结构：

```text
/hy-tmp/YingMusic-Singer-Plus/
  src/YingMusicSinger/...
  examples/hf_space/lyric_edit/...
  LICENSE  LICENSE-STABILITY  README.md
```

---

## 7. 阶段 3：Python 环境与依赖

容器 Python 3.11 缺少 `ensurepip`，不能直接 `python3 -m venv` 创建带 pip 的环境。本次实际落地方式：

```bash
python3 -m venv --without-pip --system-site-packages /hy-tmp/venv
# 使用系统 pip 的 --python 参数把包装进 venv，并复用系统已有 torch/torchaudio
```

关键约束（`/hy-tmp/constraints.txt`，防止依赖把 torch 升级到与 CUDA 12.2 不兼容的版本）：

```text
torch==2.4.0
torchaudio==2.4.0
torchvision==0.19.0
numpy==2.1.2
```

安装命令（国内源）：

```bash
pip --python /hy-tmp/venv/bin/python install -i https://pypi.tuna.tsinghua.edu.cn/simple \
  -r /hy-tmp/req-min.txt -c /hy-tmp/constraints.txt
```

本次实际最小依赖清单（`/hy-tmp/req-min.txt` 摘要）：`fastapi`、`uvicorn[standard]`、`python-multipart`、`demucs==4.0.1`、`faster-whisper==1.2.1`、`scipy`、`pyloudnorm`、`librosa==0.10.2.post1`、`soundfile==0.13.1`、`hydra-core==1.3.2`、`omegaconf`、`pypinyin`、`cn2an`、`jieba`、`onnxruntime`、`phonemizer`、`LangSegment`、`py3langid`、`inflect`、`safetensors`、`tokenizers`、`transformers==4.57.6`、`x-transformers==2.1.2`、`vector-quantize-pytorch==1.23.2`、`ema-pytorch==0.7.7`、`einops==0.8.1`、`einops-exts==0.0.4`、`alias-free-torch==0.0.6`、`torchdiffeq==0.2.5`、`torchsde==0.2.6`、`rotary-embedding-torch==0.8.9`、`julius`、`argbind` 等。

额外安装 `descript-audio-codec==1.0.0` 与 `descript-audiotools==0.7.2`（`dac` 模块需要 `audiotools`；后者会把 protobuf 降到 3.19.6，不影响本推理流程）。

冒烟检查：

```bash
cd /hy-tmp/YingMusic-Singer-Plus
PYTHONPATH=/hy-tmp/YingMusic-Singer-Plus:/hy-tmp/song-of-theseus \
  /hy-tmp/venv/bin/python -c "from src.YingMusicSinger.infer.YingMusicSinger import YingMusicSinger; print('ok')"
```

成功输出（会提示 flash_attn 未安装自动禁用，不影响）。  
Song of Theseus 冒烟导入也通过。

---

## 8. 阶段 4：下载并放置模型（国内 ModelScope 源）

容器内访问 ModelScope 很快，直接用 HTTP resolve 下载：

```bash
mkdir -p /hy-tmp/models/YingMusic-Singer-Plus /hy-tmp/models/faster-whisper-large-v3 /hy-tmp/models/torch/hub/checkpoints

# YingMusic-Singer-Plus
cd /hy-tmp/models/YingMusic-Singer-Plus
for f in config.json model.safetensors; do
  curl -L --retry 3 -C - -o "$f" "https://www.modelscope.cn/models/ASLP-lab/YingMusic-Singer-Plus/resolve/master/$f"
done

# faster-whisper-large-v3
cd /hy-tmp/models/faster-whisper-large-v3
for f in config.json preprocessor_config.json tokenizer.json vocabulary.json model.bin; do
  curl -L --retry 3 -C - -o "$f" "https://www.modelscope.cn/models/Systran/faster-whisper-large-v3/resolve/master/$f"
done

# htdemucs
curl -L --retry 3 -C - -o /hy-tmp/models/torch/hub/checkpoints/955717e8-8726e21a.th \
  "https://dl.fbaipublicfiles.com/demucs/hybrid_transformer/955717e8-8726e21a.th"
```

实测文件大小：`model.safetensors` 2,910,134,776；`model.bin` 3,087,284,237；htdemucs 84,141,911。  
检查就绪：

```bash
cd /hy-tmp/song-of-theseus
PYTHONPATH=/hy-tmp/YingMusic-Singer-Plus:/hy-tmp/song-of-theseus \
YINGSTUDIO_DATA_ROOT=/hy-tmp/song-data YINGSTUDIO_MODEL_ROOT=/hy-tmp/models \
YINGMUSIC_PLUS_ROOT=/hy-tmp/YingMusic-Singer-Plus TORCH_HOME=/hy-tmp/models/torch \
HF_HOME=/hy-tmp/cache/huggingface HF_HUB_CACHE=/hy-tmp/cache/huggingface/hub \
/hy-tmp/venv/bin/python -c "import model_assets as m; print(m.setup_state()['ready'])"
# 输出 True
```

---

## 9. 阶段 5：构建前端与启动服务

```bash
export PATH=/hy-tmp/node-v22.17.0-linux-x64/bin:$PATH
cd /hy-tmp/song-of-theseus/frontend
npm ci --registry=https://registry.npmmirror.com
npm run build        # 生成 frontend/dist
```

创建启动脚本 `/hy-tmp/start_theseus.sh`（后台启动）：

```bash
#!/bin/bash
export PATH=/hy-tmp/venv/bin:/hy-tmp/node-v22.17.0-linux-x64/bin:$PATH
export PYTHONPATH=/hy-tmp/YingMusic-Singer-Plus:/hy-tmp/song-of-theseus
export YINGSTUDIO_HOST=0.0.0.0
export YINGSTUDIO_PORT=23253
export YINGSTUDIO_DATA_ROOT=/hy-tmp/song-data
export YINGSTUDIO_MODEL_ROOT=/hy-tmp/models
export YINGMUSIC_PLUS_ROOT=/hy-tmp/YingMusic-Singer-Plus
export TORCH_HOME=/hy-tmp/models/torch
export HF_HOME=/hy-tmp/cache/huggingface
export HF_HUB_CACHE=/hy-tmp/cache/huggingface/hub
export HF_HUB_DISABLE_TELEMETRY=1
export PYTHONUTF8=1
export PYTHONIOENCODING=utf-8
cd /hy-tmp/YingMusic-Singer-Plus   # 关键：YingMusic 代码使用 ./src/... 相对路径
exec /hy-tmp/venv/bin/python /hy-tmp/song-of-theseus/app.py
```

启动与健康检查：

```bash
chmod +x /hy-tmp/start_theseus.sh
cd /hy-tmp && nohup /hy-tmp/start_theseus.sh > /hy-tmp/logs/app.log 2>&1 &
curl -s http://127.0.0.1:23253/api/health
```

预期返回 `online:true`、`device:"cuda"`、`gpu_name:"NVIDIA GeForce RTX 3090"`、`gpu_util_percent` 等字段。  
**关键坑**：启动时必须 `cd /hy-tmp/YingMusic-Singer-Plus`，否则首次推理会报找不到 `./src/YingMusicSinger/utils/f5_tts/g2p/g2p/vocab.json`。

### 本机 SSH 隧道（推荐，不暴露公网端口）

本机运行 `云GPU_SSH部署方案/tunnel.py`（paramiko 端口转发）：

- 本机 `127.0.0.1:23253` → 远端容器 `127.0.0.1:23253`
- 本机浏览器访问：`http://127.0.0.1:23253`
- 检查：`http://127.0.0.1:23253/api/health` 返回正常

---

## 10. 阶段 6：端到端测试（官方样例）

### 10.1 准备测试 MP3 与 LRC

- 官方样例：`/hy-tmp/YingMusic-Singer-Plus/examples/hf_space/lyric_edit/SingEdit_ZH_01.wav`
- 转成 MP3（用户要求）：

```bash
ffmpeg -y -loglevel error -i /hy-tmp/YingMusic-Singer-Plus/examples/hf_space/lyric_edit/SingEdit_ZH_01.wav \
  -codec:a libmp3lame -b:a 192k /hy-tmp/projects/SingEdit_ZH_01.mp3
```

- 原词：`天青色等烟雨 / 而我在等你 / 炊烟袅袅升起`
- 新词：`阳光中赏花香 / 花瓣在飘落 / 山间幽静致远`
- 测试用 LRC：

```text
[00:00.00]天青色等烟雨
[00:02.16]而我在等你
[00:04.33]炊烟袅袅升起
```

### 10.2 API 调用链（本次实际验证）

1. `POST /api/projects`：上传 MP3 + LRC 创建项目；
2. 轮询 `GET /api/jobs/{id}` 直到 status=`succeeded`（注意：状态是 `succeeded` 不是 `done`）——人声/伴奏分离完成；
3. `PUT /api/projects/{id}/lines`：写入 3 句改词；
4. `POST /api/projects/{id}/preview`：单句试听（8 步）→ `succeeded`，下载 `/lines/0/preview/generated`；
5. `POST /api/projects/{id}/generate`：整曲 3 句重唱（32 步）→ `succeeded`，生成 `edited-vocals`；
6. `POST /api/projects/{id}/vocal-draft/mix`：合成最终成品 → `GET /api/projects/{id}/assets/final` 下载 WAV。

### 10.3 测试产物

已回传本机：`云GPU_SSH部署方案/outputs_official_test/`

| 文件 | 大小 | SHA-256 前缀 |
|---|---|---|
| `final.wav`（最终成品） | 1,148,236 | `d0d9f26db272…` |
| `edited_vocals.wav`（改词人声） | 1,148,236 | `b7a7c4965fec…` |
| `accompaniment.wav`（分离伴奏） | 1,148,236 | `093af7979113…` |
| `original_vocals.wav`（原唱人声） | 1,148,236 | `051510b17f1b…` |
| `original.mp3`（上传原曲） | 157,869 | — |
| `original_SingEdit_ZH_01.wav`（官方原始 WAV） | 2,505,010 | — |

全部 WAV 为 44.1kHz 双声道、6.509 秒；sha256 各不相同。

---

## 11. 阶段 7：功能定制（已上线）

### 11.1 字体放大
- 直接修改 `frontend/src/styles.css`：所有 `font-size`/`font` 声明 ×1.5，最小 14px；正文/按钮 16px；左侧栏 248px→300px。  
- 构建后生效，强制刷新即可。

### 11.2 批量改唱 · 一键导入歌词
- 新增按钮（位于“导出原词 LRC / 导出改词 LRC”和“添加歌词行”之间）：**批量改唱 · 导入歌词**；
- 弹窗支持粘贴（每行一句）或导入 TXT/LRC（自动去掉 `[mm:ss.xx]` 时间戳）；
- 提供“仅导入歌词”和“导入并批量改唱”两个按钮；导入行数超过当前句数会提示；少于当前句数则保留后面原句；
- 仅新增代码，未破坏原有逐句编辑/试听/生成逻辑。  
- 关键文件：`frontend/src/App.tsx`、`frontend/src/styles.css`。

### 11.3 GPU 利用率显示
- 后端 `server.py` 的 `/api/health` 新增 `gpu_util_percent`：通过 `nvidia-smi --query-gpu=utilization.gpu --format=csv,noheader,nounits` 读取（2 秒超时，异常返回 null）；
- 前端 `types.ts` 增字段，`App.tsx`「本地引擎」卡片新增一行显示 `GPU 利用率 xx%`。

---

### 11.4 导出改词 LRC
- 在「导出原词 LRC」旁新增 **「导出改词 LRC」** 按钮；
- 导出每句修改后的歌词（`edited`，空则回退原词）并保留原句起唱时间戳，文件名 `<工程名>-改词.lrc`；
- 浏览器可直接打开为文本，或再次导入 LRC 使用。

## 12. 阶段 8：缺陷修复（超长句 + 失败重试）

### 12.1 超长句自动截断（根因与修复）

- 根因：LRC 解析把下一句时间戳作为本句结束；若下一句时间戳缺失或中间有间奏，一行可能超过 45 秒（本次样例第 38 句 04:19.02→05:25.88 = 66.86 秒）。
- 修复（`workflow.py::normalize_long_segments`）：
  - 在 `prepare_session` 解析完 LRC/Whisper 后调用；
  - 在 `POST /api/projects/{id}/generate` 开头对已有工程再调用并保存；
  - 对时长 ≥30 秒的句子，在分离人声轨上按 50ms 窗口算 RMS；从第一个有效人声开始，遇到第一次持续 >0.8 秒静音即停止，句尾加 0.35 秒，并强制不超过 30 秒（不超 44.5 秒限制），不覆盖下一句起点。
- 验证：当前《成都》工程第 18 句“春”从 `114.18–150.09`（35.91s）裁剪为 `114.18–116.38`（2.2s）；超长列表归零。

### 12.2 失败/重试复用已完成分句

- 修复（`server.py::_request_song_generation_locked`）：
  - 维护最近 30 条同工程生成记录的按句缓存（key = 句索引 + 歌词）；
  - 只允许相同 `steps` 与 `pitch_shift` 的缓存复用；
  - 校验缓存 `.npy` 的采样长度与当前句子时间完全一致（`int(end*44100)-int(start*44100)`）；
  - 新建本次 run 目录时，把可复用分句复制进去；仅对缺失/歌词变更/时间变更的句子创建 `generate_line` 任务；
  - 若全部句子可复用（missing 为空），直接创建 `finalize` 任务，不调用 GPU 重新采样。
- 验证：在《成都》工程重试时返回 `reused_lines: 37`，队列显示“重试剩余 0 句 · 复用已完成 37 句”，约 8 秒完成“改词人声版已就绪”。

---

## 13. Git 与备份

- 本地代码仓库：`G:/ai_project/原歌曲不改曲改词原声翻唱/云GPU_SSH部署方案/SongOfTheseus-src`
  - `d0d7a72` — feat: Song of Theseus local snapshot with batch lyric import, GPU utilization, larger fonts
  - `0c33f58` — fix: normalize overlong LRC segments and reuse cached line chunks on retry
  - `02c5ca2` — feat: add export for modified lyrics LRC
- 远端备份（/hy-tmp/song-of-theseus/）：`server.py.bak_resume`、`workflow.py.bak_resume`、`App.tsx.bak_batch`、`styles.css.bak_batch`、`server.py.bak_gpu` 等。
- `.gitignore` 已排除 `.env`、模型/音频产物、`node_modules`、`frontend/dist`、`outputs` 等。

---

## 14. 日常使用与运维

| 操作 | 命令 / 位置 |
|---|---|
| 打开界面 | 本机运行隧道脚本后访问 `http://127.0.0.1:23253`（本机浏览器） |
| 查看健康状态 | `curl -s http://127.0.0.1:23253/api/health` |
| 应用日志 | `/hy-tmp/logs/app.log` |
| 启动服务 | `cd /hy-tmp && nohup /hy-tmp/start_theseus.sh > /hy-tmp/logs/app.log 2>&1 &` |
| 重启服务（安全方式） | 用 `/proc` 找到 `/hy-tmp/venv/bin/python /hy-tmp/song-of-theseus/app.py` 进程 PID 后 `kill <pid>`，再执行启动命令 |
| 输出目录 | 远端 `/hy-tmp/song-data/sessions/<project_id>/`；批量成品在 `/hy-tmp/outputs/`（本机回传目录：`云GPU_SSH部署方案/outputs_official_test/`） |
| 费用 | 实例约 ¥1.2/小时 + 数据盘 100GB×¥0.0004/GB/小时 ≈ ¥1.24/小时；不用时请停止/销毁实例 |
| 数据盘保留 | 关机仅保留 72 小时，成品及时下载回本机 |

**重要提醒**：当前云实例仍可能处于运行计费状态；使用完毕请让我停掉/销毁，避免持续计费。

---

## 15. 常见故障排查

| 现象 | 原因 | 处理 |
|---|---|---|
| 启动后首次推理报找不到 `./src/.../vocab.json` | 应用启动 cwd 不是 YingMusic 根目录 | 启动脚本必须先 `cd /hy-tmp/YingMusic-Singer-Plus` |
| 报 `第 N 句超过 45 秒` | LRC 某句吸收了间奏/尾奏 | 已由 `normalize_long_segments` 自动截断；仍异常时在界面把该句结束时间改成实际句尾 |
| 失败后要全部重跑 | 旧任务没有复用逻辑 | 已修复：重试自动复用已完成且时长匹配的分句 |
| 模型页显示未就绪 | 模型文件路径/大小不对 | 核对 `/hy-tmp/models/` 文件大小；或执行 `python -c "import model_assets as m; print(m.setup_state())"` |
| 页面字体太小 | 原 UI 默认字号 7–12px | 已整体放大（本机 Ctrl+F5 强制刷新） |
| GPU 利用率不显示 | 旧前端缓存 | Ctrl+F5 刷新；检查 API 是否返回 `gpu_util_percent` |
| Node 安装/构建失败 | 系统 Node v14 太旧 | 使用 `/hy-tmp/node-v22.17.0-linux-x64/bin` 并添加到 PATH |
| `python3 -m venv` 失败 | 容器缺 ensurepip | 用 `python3 -m venv --without-pip --system-site-packages /hy-tmp/venv`，用系统 `pip --python` 安装 |
| 想从手机直接访问 | 目前只做了本机 127.0.0.1 隧道 | 需要在云厂商控制台开放端口映射，或另外建公网隧道；不要暴露无认证服务到公网 |

---

## 16. 合规提醒

- 上传/改词使用的原曲、伴奏、原唱音色必须是你本人创作、已获授权或可合法使用的素材；
- 公开传播需按平台要求标注 AI 生成内容；声音克隆/原唱音色使用需取得相应授权；
- 模型与代码许可：Song of Theseus AGPL-3.0-only；YingMusic-Singer-Plus CC BY 4.0（VAE 适用 Stability AI 例外条款）；使用前请保留许可声明。

---

## 17. 方案复核记录（2026-12-20 复核）

本次对文档和线上实际状态做了只读复核：

| 复核项 | 结果 |
|---|---|
| 本地代码仓库状态 | `SongOfTheseus-src` 工作区干净；最新 3 个提交 `d0d7a72`、`0c33f58`、`02c5ca2` 均在本地；无 `.env`、模型、音频被纳入提交 |
| 本地与远端代码一致性 | `server.py`、`workflow.py`、`frontend/src/App.tsx`、`styles.css`、`types.ts` 的 SHA-256 在本地仓库与远端 `/hy-tmp/song-of-theseus/` 完全一致 |
| 服务状态 | 远端 `/hy-tmp/venv/bin/python /hy-tmp/song-of-theseus/app.py` 进程存活；`/api/health` 返回 online=true、device=cuda、RTX 3090、`gpu_util_percent` 正常；无 queued/running 任务 |
| 模型文件 | 三个模型大小与文档一致（YingMusic 2,910,134,776 / Whisper 3,087,284,237 / htdemucs 84,141,911 字节） |
| 前端产物 | 最新构建 `index-DNccZSGZ.js`、`index-bEV96f1r.css`，本地隧道 `http://127.0.0.1:23253` 可访问，且包含“导出改词 LRC”按钮 |
| 本地隧道 | `tunnel.py` 进程存活（本机 pid 689），`127.0.0.1:23253` 转发正常 |
| 测试产物 | `outputs_official_test/` 6 个文件均在：4 个 WAV + original.mp3 + original_SingEdit_ZH_01.wav |
| 计费状态 | 截至复核时云实例仍在运行，约 ¥1.24/小时；不用时请停止/销毁 |
| 文档同步 | 已把“导出改词 LRC”、`02c5ca2` 提交、`.env` 说明、11.4 节和本复核记录补入本文档 |

**复核结论**：本文档的步骤与当前运行状态一致，按文档可从 SSH 接入完整复现到测试完成；未发现未同步的代码差异。唯一需你决定的是：云实例是否继续运行或停止计费。
