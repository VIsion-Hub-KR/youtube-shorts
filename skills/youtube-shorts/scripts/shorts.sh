#!/bin/bash
# shorts.py를 필요한 패키지와 함께 실행한다. 사용법은 shorts.py 맨 위에 있다.
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
exec uv run --no-project --python 3.12 --with skia-python --with numpy --with scipy --with pillow --with opencv-python-headless python "$(cd "$(dirname "$0")" && pwd)/shorts.py" "$@"
