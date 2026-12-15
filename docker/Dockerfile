FROM docker.io/library/python:3.12.16-slim-bookworm@sha256:1475c4f5b6bcb7d35e57661d6f5d7429ec4041275633c15f2b49350ac898276d AS base
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PYTHONNOUSERSITE=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 PIP_NO_CACHE_DIR=1 \
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 \
    HOME=/tmp MPLCONFIGDIR=/tmp/mpl XDG_CACHE_HOME=/tmp/cache
WORKDIR /opt/ui

FROM base AS wheels
COPY --chmod=0444 requirements.txt runtime.lock verification.lock pins.py ./
RUN --network=none python pins.py input
RUN python -m pip --isolated download --disable-pip-version-check --no-cache-dir --index-url https://pypi.org/simple --only-binary=:all: --no-deps --require-hashes -d /wheels -r runtime.lock -r verification.lock

FROM wheels AS verify
RUN --network=none python -m venv /verify && /verify/bin/python -m pip install --no-cache-dir --no-index --find-links=/wheels --only-binary=:all: --require-hashes --no-compile -r runtime.lock -r verification.lock && /verify/bin/python -m pip check && /verify/bin/python pins.py full && touch /verified

FROM wheels AS minimal
COPY --chmod=0444 trim.py ./
COPY --from=verify /verified /verified
RUN --network=none python -m venv /runtime && /runtime/bin/python -m pip install --no-cache-dir --no-index --find-links=/wheels --only-binary=:all: --require-hashes --no-compile -r runtime.lock && /runtime/bin/python trim.py && /runtime/bin/python -m pip check && /runtime/bin/python pins.py runtime

FROM base AS ui
ENV PATH="/runtime/bin:$PATH" PYTHONPATH=/opt/ui/src
RUN --network=none groupadd -g 10001 sentinel && useradd --no-log-init -u 10001 -g 10001 -M -d /nonexistent -s /usr/sbin/nologin sentinel
RUN --network=none install -d -m 0755 /opt/ui /opt/ui/.streamlit /opt/ui/src /opt/ui/src/sentinelids /opt/ui/src/sentinelids/app /opt/ui/src/sentinelids/core
COPY --from=minimal /runtime /runtime
COPY --chmod=0444 runtime.lock pins.py guard.py serve.py smoke.py ./
COPY --chmod=0444 .streamlit/config.toml .streamlit/config.toml
COPY --chmod=0444 src/sentinelids/__init__.py src/sentinelids/__init__.py
COPY --chmod=0444 src/sentinelids/app/__init__.py src/sentinelids/app/__init__.py
COPY --chmod=0444 src/sentinelids/app/alerts.py src/sentinelids/app/alerts.py
COPY --chmod=0444 src/sentinelids/app/artifacts.py src/sentinelids/app/artifacts.py
COPY --chmod=0444 src/sentinelids/app/audit.py src/sentinelids/app/audit.py
COPY --chmod=0444 src/sentinelids/app/dashboard.py src/sentinelids/app/dashboard.py
COPY --chmod=0444 src/sentinelids/app/session.py src/sentinelids/app/session.py
COPY --chmod=0444 src/sentinelids/app/ui.py src/sentinelids/app/ui.py
COPY --chmod=0444 src/sentinelids/core/__init__.py src/sentinelids/core/__init__.py
COPY --chmod=0444 src/sentinelids/core/bundles.py src/sentinelids/core/bundles.py
COPY --chmod=0444 src/sentinelids/core/contracts.py src/sentinelids/core/contracts.py
COPY --chmod=0444 src/sentinelids/core/explanations.py src/sentinelids/core/explanations.py
COPY --chmod=0444 src/sentinelids/core/integrity.py src/sentinelids/core/integrity.py
COPY --chmod=0444 src/sentinelids/core/metrics.py src/sentinelids/core/metrics.py
COPY --chmod=0444 src/sentinelids/core/preprocessing.py src/sentinelids/core/preprocessing.py
COPY --chmod=0444 src/sentinelids/core/scoring.py src/sentinelids/core/scoring.py
COPY --chmod=0444 src/sentinelids/core/validation.py src/sentinelids/core/validation.py
RUN --network=none chmod 0755 /opt/ui /opt/ui/.streamlit /opt/ui/src /opt/ui/src/sentinelids /opt/ui/src/sentinelids/app /opt/ui/src/sentinelids/core
USER 10001:10001
RUN --network=none python -c 'import importlib.util, os, sys; from pathlib import Path; paths = [Path("/opt/ui") / p for p in (".", ".streamlit", "src", "src/sentinelids", "src/sentinelids/app", "src/sentinelids/core")]; print("B33_IMPORT_PATH", sys.path, [(str(p), oct(p.stat().st_mode & 0o777), p.stat().st_uid, os.access(p, os.X_OK)) for p in paths], flush=True); assert os.getuid() == 10001 and all(p.stat().st_uid == 0 and p.stat().st_mode & 0o777 == 0o755 and os.access(p, os.X_OK) and not os.access(p, os.W_OK) for p in paths); spec = importlib.util.find_spec("sentinelids"); assert spec is not None and spec.origin == "/opt/ui/src/sentinelids/__init__.py"; print("B33_IMPORT_ORIGIN", spec.origin)'
RUN --network=none python pins.py runtime && python -m pip check && scratch="$(mktemp -d /tmp/b33-smoke.XXXXXX)" && trap 'rm -rf -- "$scratch"' EXIT && HOME="$scratch" MPLCONFIGDIR="$scratch/mpl" XDG_CACHE_HOME="$scratch/cache" TMPDIR="$scratch" python smoke.py imports
EXPOSE 8501/tcp
HEALTHCHECK --interval=10s --timeout=5s --start-period=25s --retries=3 CMD ["python","smoke.py","health"]
ENTRYPOINT ["python","serve.py"]
