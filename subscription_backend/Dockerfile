ARG BASE=python:3.13-slim
FROM ${BASE}
LABEL org.opencontainers.image.source="https://github.com/GuardSkill/CFOpt"
LABEL org.opencontainers.image.description="Private CFOpt Mihomo subscription backend"
# The pinned upstream release is verified before installing the probe binary.
ARG MIHOMO_VERSION=v1.19.35
ARG MIHOMO_SHA256=798912cbd19709af3851cfa774870c60750f6475d78dbf3379b56c68cd81ed6f
RUN python -c "import gzip, hashlib, os, pathlib, urllib.request; v=os.environ['MIHOMO_VERSION']; expected=os.environ['MIHOMO_SHA256']; url=f'https://github.com/MetaCubeX/mihomo/releases/download/{v}/mihomo-linux-amd64-compatible-{v}.gz'; data=urllib.request.urlopen(url, timeout=90).read(); assert hashlib.sha256(data).hexdigest()==expected, 'Mihomo checksum mismatch'; p=pathlib.Path('/usr/local/bin/mihomo'); p.write_bytes(gzip.decompress(data)); p.chmod(0o755); pathlib.Path('/usr/local/share/mihomo-LICENSE').write_bytes(urllib.request.urlopen(f'https://raw.githubusercontent.com/MetaCubeX/mihomo/{v}/LICENSE', timeout=30).read())"
WORKDIR /app
COPY --chown=1000:1000 --chmod=0444 server.py /app/server.py
ENV CFOPT_BIND=0.0.0.0 CFOPT_PORT=8787 CFOPT_DATA_DIR=/data PYTHONDONTWRITEBYTECODE=1 CFOPT_PROBE_BIN=/usr/local/bin/mihomo
USER 1000:1000
EXPOSE 8787
HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8787/health', timeout=3).read()"]
CMD ["python", "/app/server.py"]
