# Docker 部署（CUDA 12.1 / PyTorch 2.4.0）

> **状态确认**：本 Docker 版本目前只完成文件编写与静态检查，**尚未在实际 Docker 主机上执行 `docker build` / `docker compose up` 验证**（本次实战环境是无 Docker 的容器）。已实战验证的方案见 [`../docs/PRACTICED_DEPLOYMENT_CN.md`](../docs/PRACTICED_DEPLOYMENT_CN.md)。

这是本项目新增的 Docker 版本，与容器内直接部署的验证环境保持一致：**Python 3.11 + PyTorch 2.4.0 + CUDA 12.1**，兼容最高支持 CUDA 12.2 的显卡驱动（例如 535 系列驱动），也适用于更新驱动 / 更高 CUDA 的机器。

## 前置条件

- Linux 宿主机（或 Windows + WSL2 Docker Desktop）
- Docker Engine / Docker Desktop（带 Compose v2）
- NVIDIA 显卡驱动（支持 CUDA 12.1/12.2 及以上）
- NVIDIA Container Toolkit（使 `--gpus all` 可用）
- 磁盘预留 ≥40GB（镜像 + 模型 + 输出）
- 网络：构建时会访问 npm/PyPI/GitHub（已使用 npmmirror、清华 PyPI；GitHub 访问不了的网络，请见下方 `PLUS_REPO_URL` 参数）

验证 GPU Docker：

```bash
docker run --rm --gpus all nvidia/cuda:12.1.1-base-ubuntu22.04 nvidia-smi
```

## 构建并启动

在仓库根目录执行：

```bash
cd /path/to/bugaiqu-gaici-fanchang

# 可选：把数据目录放到指定位置（默认是仓库根目录下的 data/）
export SONG_OF_THESEUS_DATA=$PWD/data

docker compose -f docker/docker-compose.yml up -d --build
```

启动后访问：`http://<宿主机IP>:23253`（本机即 <http://localhost:23253>）。

查看状态/日志：

```bash
docker compose -f docker/docker-compose.yml ps
docker compose -f docker/docker-compose.yml logs -f --tail=100
curl -s http://127.0.0.1:23253/api/health
```

停止：

```bash
docker compose -f docker/docker-compose.yml down
```

## 模型准备（推荐国内源）

`./data` 会挂载到容器 `/data`；把模型放到以下精确路径（与直接部署一致）：

```text
./data/
  models/
    YingMusic-Singer-Plus/
      model.safetensors          # 约 2.91GB
      config.json
    faster-whisper-large-v3/
      model.bin                  # 约 3.09GB
      config.json
      preprocessor_config.json
      tokenizer.json
      vocabulary.json
    torch/hub/checkpoints/
      955717e8-8726e21a.th       # htdemucs，约 84MB
  song-data/                     # 应用会话/工程数据（自动创建）
```

YingMusic-Singer-Plus 与 faster-whisper-large-v3 可从 ModelScope 下载：

- <https://www.modelscope.cn/models/ASLP-lab/YingMusic-Singer-Plus>
- <https://www.modelscope.cn/models/Systran/faster-whisper-large-v3>

htdemucs：`https://dl.fbaipublicfiles.com/demucs/hybrid_transformer/955717e8-8726e21a.th`

或者：如果容器可以访问 Hugging Face，也可以进入页面设置页点官方下载；但国内网络推荐提前按上面路径放好，程序检测到文件齐全会直接标记 ready。

## 构建参数（可按需覆盖）

```bash
docker compose -f docker/docker-compose.yml build \
  --build-arg PIP_INDEX_URL=https://pypi.tuna.tsinghua.edu.cn/simple \
  --build-arg NPM_REGISTRY=https://registry.npmmirror.com \
  --build-arg PLUS_REPO_URL=https://github.com/ASLP-lab/YingMusic-Singer-Plus.git
```

GitHub 拉取 YingMusic 源码困难时，可把 `PLUS_REPO_URL` 换成可访问的镜像/代理地址，或改 `docker/Dockerfile` 的 `plus-source` 阶段为本地源码拷贝。

## 与原 Dockerfile 的关系

- 仓库根目录的 `Dockerfile` 和 `deploy/` 是上游原始部署方式（CUDA 12.8.1 + PyTorch 2.9.1），保留未删；
- `docker/Dockerfile` + `docker/docker-compose.yml` 是本项目新增的兼容版本（CUDA 12.1 + PyTorch 2.4.0），更适配 CUDA 12.2 驱动环境。两者不要同时映射同一端口 `23253`。

## 注意

- 本 Docker 版本已通过 Dockerfile/Compose 文件编写并做了静态检查，但未在当前无 Docker 的云容器内实际执行 `docker build`（当前运行实例就是容器，没有 Docker daemon）；首次在有 Docker 的机器上构建时，如遇依赖版本/网络问题，请按报错调整。
