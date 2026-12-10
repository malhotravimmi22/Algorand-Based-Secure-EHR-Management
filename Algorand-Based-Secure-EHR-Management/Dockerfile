# Ubuntu 22.04 LTS container base; research host baseline is Ubuntu 22.04.2 LTS.
# Docker Engine 24.0.6 is the documented host runtime.
FROM ubuntu:22.04
ENV DEBIAN_FRONTEND=noninteractive \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1
WORKDIR /app
RUN apt-get update \
    && apt-get install -y --no-install-recommends python3.10 python3-pip ca-certificates \
    && rm -rf /var/lib/apt/lists/*
COPY requirements.txt ./requirements.txt
RUN python3.10 -m pip install --no-cache-dir -r requirements.txt
COPY . .
EXPOSE 5000
CMD ["python3.10", "-m", "backend.app"]
