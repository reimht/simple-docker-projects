FROM docker.io/library/python:3.13-slim
ENV PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 HOME=/tmp
RUN apt-get update && apt-get install -y --no-install-recommends \
    libglib2.0-0 libgomp1 tesseract-ocr-deu tesseract-ocr && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir --no-compile --index-url https://download.pytorch.org/whl/cpu \
    torch==2.16.0+cpu torchvision==0.29.2+cpu
RUN pip install --no-cache-dir --no-compile docling==2.159.2 docling-core==2.110.0 \
    docling-parse==7.29.1 docling-ibm-models==4.0.6 transformers==5.27.1
COPY modelle.py /opt/modelle.py
RUN python /opt/modelle.py /modelle
RUN apt-get update && apt-get install -y --no-install-recommends poppler-utils && rm -rf /var/lib/apt/lists/*
ENV HF_HUB_OFFLINE=1
WORKDIR /sammlung
ENTRYPOINT ["python", "docling_html.py", "--modelle", "/modelle"]
