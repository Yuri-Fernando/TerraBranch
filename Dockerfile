FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /workspace
COPY pyproject.toml README.md LICENSE ./
COPY src ./src
COPY configs ./configs
COPY benchmarks ./benchmarks
RUN python -m pip install --upgrade pip && python -m pip install .

ENTRYPOINT ["terrabench"]
CMD ["demo"]

