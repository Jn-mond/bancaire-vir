# BANCAIRE-VIR - environnement de construction et de test reproductible
#   docker build -t bancaire-vir .
#   docker run --rm bancaire-vir            (lance make ci)
FROM python:3.13-slim-bookworm

RUN apt-get update \
 && apt-get install -y --no-install-recommends gnucobol3 make \
 && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements-dev.txt .
RUN pip install --no-cache-dir -r requirements-dev.txt

COPY . .
CMD ["make", "ci"]
