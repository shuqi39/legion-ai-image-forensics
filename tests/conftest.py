import os
import uuid
from pathlib import Path

import pytest

# 注意：Windows 沙箱下 tempfile.mkdtemp 创建的目录内可能无法再建子目录，
# 因此这里统一使用仓库外的固定工作目录（work/ 已在 .gitignore 之外，不随仓库提交）。
_WORK = Path(__file__).resolve().parents[1] / ".test-work"
_RUNTIME = _WORK / "legion-test-runtime"
_CASES = _WORK / "legion-test-cases"
_RUNTIME.mkdir(parents=True, exist_ok=True)
_CASES.mkdir(parents=True, exist_ok=True)

# 在导入 app 之前指向工作目录，避免 import 时触碰默认的 /root/autodl-tmp 路径。
_DEFAULTS = {
    "LEGION_ROOT": _RUNTIME / "LEGION",
    "LEGION_INPUT_DIR": _RUNTIME / "LEGION" / "inference_data",
    "LEGION_OUTPUT_DIR": _RUNTIME / "LEGION" / "outputs" / "inference",
    "LEGION_UI_INFERENCE_LOG": _RUNTIME / "logs" / "ui.log",
    "LEGION_ENV_PREFIX": _RUNTIME / "conda-env",
    "LEGION_CONDA_BIN": _RUNTIME / "conda",
    "LEGION_CLASSIFIER_SCRIPT": _RUNTIME / "LEGION" / "scripts" / "cls" / "classify_directory.py",
    "LEGION_CLASSIFIER_MODEL": _RUNTIME / "models" / "clip",
    "LEGION_CLASSIFIER_CHECKPOINT": _RUNTIME / "models" / "best_head.pt",
    "LEGION_INFER_SCRIPT": _RUNTIME / "LEGION" / "scripts" / "loc_exp" / "infer.sh",
    "LEGION_LOCALIZATION_MODEL": _RUNTIME / "models" / "legion_LE",
}
for _key, _value in _DEFAULTS.items():
    os.environ.setdefault(_key, str(_value))


@pytest.fixture
def case_dir():
    path = _CASES / f"case-{uuid.uuid4().hex[:8]}"
    path.mkdir()
    return path