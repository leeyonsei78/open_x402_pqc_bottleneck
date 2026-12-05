"""Record Windows/Python backend availability for reproducibility."""

from __future__ import annotations

import argparse
import importlib.metadata
import importlib.util
import os
import platform
import shutil
from pathlib import Path

from simulator.signing import backend_probe


def package_version(name: str) -> str:
    try:
        return importlib.metadata.version(name)
    except importlib.metadata.PackageNotFoundError:
        return "not installed"


def write_notes(repo_root: Path) -> Path:
    artifact = repo_root / "paper" / "artifacts" / "env_notes.md"
    artifact.parent.mkdir(parents=True, exist_ok=True)
    cl_path = shutil.which("cl")
    falcon_python = importlib.util.find_spec("falcon_python")
    lines = [
        "# M0–M1 환경 기록",
        "",
        "- 생성 스크립트: `benchmarks/env_check.py`",
        f"- OS: `{platform.platform()}`",
        f"- Python: `{platform.python_version()}`",
        f"- `dilithium-py`: `{package_version('dilithium-py')}`",
        f"- `pqcrypto`: `{package_version('pqcrypto')}`",
        f"- MSVC `cl`: `{cl_path or '미검출'}`",
        f"- TEMP: `{os.environ.get('TEMP', '미설정')}`",
        "",
        "## 백엔드 판정",
        "",
        f"- `dilithium-py`: {backend_probe()['dilithium-py']}. "
        "ML-DSA-44/65의 기본 경로로 사용한다.",
        f"- `pqcrypto` Falcon-512: {backend_probe()['pqcrypto-falcon']}. "
        "Python 3.13 Windows 사전 빌드 wheel이므로 로컬 C 컴파일은 하지 않는다.",
        f"- 순수 Python Falcon: {backend_probe()['falcon-pure-python']}.",
        f"- `falcon-python` 모듈: `{'available' if falcon_python else 'unavailable'}`. "
        "현재 Python 3.13용 검증된 순수 Python 대체 패키지는 사용하지 않는다.",
        "",
        "## 해석 제한",
        "",
        "ML-DSA 지연은 순수 Python 백엔드의 측정이며 native 백엔드와 지연을 "
        "직접 비교하지 않는다. Falcon은 순수 Python 경로가 확보되지 않아 "
        "설치된 경우에만 `backend=native`(사전 빌드 wheel)로 측정하고, "
        "미설치 환경에서는 CSV에 `status=unavailable`로 남긴다.",
        "",
    ]
    artifact.write_text("\n".join(lines), encoding="utf-8", newline="\n")
    return artifact


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--repo-root", type=Path, default=Path(__file__).resolve().parents[1]
    )
    args = parser.parse_args()
    print(write_notes(args.repo_root.resolve()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
