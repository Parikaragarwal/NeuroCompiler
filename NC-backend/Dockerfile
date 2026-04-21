FROM python:3.10-bullseye

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    COMPILER_GYM_CACHE=/opt/compiler_gym

WORKDIR /app

# Minimal runtime deps for CompilerGym wheels + common native libs.
# Note: CompilerGym bundles its own LLVM tools; we don't rely on system clang.
RUN apt-get update && apt-get install -y --no-install-recommends \
    ca-certificates \
    curl \
    g++ \
    clang \
    libstdc++6 \
    libgcc-s1 \
    libtinfo5 \
    libncurses5 \
    zlib1g \
  && rm -rf /var/lib/apt/lists/*

# Gym 0.21 (a CompilerGym dependency) is sensitive to modern pip.
RUN python -m pip install --no-cache-dir "pip<24" "setuptools==65.5.0" "wheel==0.38.0" "numpy<2.0.0"

COPY requirements.txt /app/requirements.txt
RUN python -m pip install --no-cache-dir -r /app/requirements.txt

# Warm CompilerGym runtime + default dataset during build so the first request
# doesn't block on downloads/installs at container startup.
RUN mkdir -p "$COMPILER_GYM_CACHE" && \
    python -c "import compiler_gym; env=compiler_gym.make('llvm-v0'); env.reset(benchmark='cbench-v1/qsort'); env.close(); print('CompilerGym warmup complete')"

COPY . /app

EXPOSE 8000

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]

