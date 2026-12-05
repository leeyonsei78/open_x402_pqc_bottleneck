# M0–M1 환경 기록

- 생성 스크립트: `benchmarks/env_check.py`
- OS: `Windows-11-10.0.26200-SP0`
- Python: `3.13.3`
- `dilithium-py`: `1.5.1`
- `pqcrypto`: `0.3.4`
- MSVC `cl`: `미검출`
- TEMP: `C:\Users\user\AppData\Local\Temp`

## 백엔드 판정

- `dilithium-py`: available. ML-DSA-44/65의 기본 경로로 사용한다.
- `pqcrypto` Falcon-512: available. Python 3.13 Windows 사전 빌드 wheel이므로 로컬 C 컴파일은 하지 않는다.
- 순수 Python Falcon: unavailable: no verified pure-Python Falcon package pinned for Python 3.13; native pre-built pqcrypto wheel is used when installed.
- `falcon-python` 모듈: `unavailable`. 현재 Python 3.13용 검증된 순수 Python 대체 패키지는 사용하지 않는다.

## 해석 제한

ML-DSA 지연은 순수 Python 백엔드의 측정이며 native 백엔드와 지연을 직접 비교하지 않는다. Falcon은 순수 Python 경로가 확보되지 않아 설치된 경우에만 `backend=native`(사전 빌드 wheel)로 측정하고, 미설치 환경에서는 CSV에 `status=unavailable`로 남긴다.
