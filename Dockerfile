# ClawHunt #1904 样品镜像：内置 LibreOffice 与开源中文字体，
# 保证 DOCX 转换不缺字；不调用任何在线转换服务。
FROM python:3.11-slim

RUN apt-get update && apt-get install -y --no-install-recommends \
    libreoffice-writer \
    fonts-noto-cjk \
    poppler-utils \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .

CMD ["bash", "setup.sh"]
