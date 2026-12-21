"""One-click dry vocal extraction using audio-separator + BS-RoFormer."""
from __future__ import annotations

import os
import shutil
from pathlib import Path

import numpy as np
import soundfile as sf

import model_assets

MODEL_FILENAME = "model_bs_roformer_ep_317_sdr_12.9755.ckpt"
YAML_FILENAME = "model_bs_roformer_ep_317_sdr_12.9755.yaml"
CHECKS_FILENAME = "download_checks.json"
BUNDLED_RESOURCES = Path(__file__).resolve().parent / "resources" / "audio-separator"


class VocalExtractionError(RuntimeError):
    """Raised when dry-vocal extraction cannot be completed."""


def model_directory() -> Path:
    configured = os.environ.get("AUDIO_SEPARATOR_MODEL_DIR")
    if configured:
        return Path(configured).expanduser()
    return model_assets.MODEL_ROOT / "audio-separator"


def model_ready() -> bool:
    return (model_directory() / MODEL_FILENAME).is_file()


def extract_dry_vocal(input_path: Path, output_dir: Path) -> Path:
    """Extract the vocal stem from input_path and return the vocals WAV path."""
    model_dir = model_directory()
    model_dir.mkdir(parents=True, exist_ok=True)
    # Keep audio-separator fully offline: provide local model metadata/config.
    for name in (CHECKS_FILENAME, YAML_FILENAME):
        source = BUNDLED_RESOURCES / name
        target = model_dir / name
        if source.is_file() and not target.is_file():
            shutil.copy2(source, target)
    if not (model_dir / MODEL_FILENAME).is_file():
        raise VocalExtractionError(
            f"未找到 BS-RoFormer 干声模型：请把 {MODEL_FILENAME} 放到 {model_dir}/"
        )
    try:
        from audio_separator.separator import Separator
    except Exception as exc:
        raise VocalExtractionError(f"audio-separator 未安装或加载失败：{exc}") from exc

    output_dir.mkdir(parents=True, exist_ok=True)
    try:
        separator = Separator(
            output_dir=str(output_dir),
            output_format="WAV",
            model_file_dir=str(model_dir),
            log_level=30,
            normalization_threshold=0.9,
        )
        separator.load_model(model_filename=MODEL_FILENAME)
        outputs = separator.separate(str(input_path))
    except Exception as exc:
        raise VocalExtractionError(f"BS-RoFormer 干声提取失败：{exc}") from exc

    candidates: list[Path] = []
    for item in outputs or []:
        path = Path(str(item))
        if not path.is_absolute():
            path = output_dir / path
        if path.is_file():
            candidates.append(path)
    if not candidates:
        candidates = sorted(output_dir.glob("*.wav"))
    vocal = next(
        (
            path for path in candidates
            if "vocal" in path.name.lower() and "instrumental" not in path.name.lower()
        ),
        None,
    )
    if vocal is None:
        vocal = next((path for path in candidates if "vocal" in path.name.lower()), None)
    if vocal is None:
        raise VocalExtractionError("干声提取完成，但没有找到人声输出文件。")
    try:
        audio, _ = sf.read(str(vocal), dtype="float32", always_2d=True)
        if len(audio) == 0 or float(np.max(np.abs(audio))) < 1e-5:
            raise VocalExtractionError(
                "干声提取结果为人声静音（请检查 audio-separator 与 rotary-embedding-torch==0.6.1 是否兼容）"
            )
    except VocalExtractionError:
        raise
    except Exception:
        pass
    return vocal
