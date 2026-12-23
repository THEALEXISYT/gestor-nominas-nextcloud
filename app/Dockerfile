# Panel, reparto automático y OCR. Va aparte del Nextcloud: no lo modifica, habla con él por su dirección.
FROM python:3.12-slim

# OCR (ocrmypdf + tesseract en español e inglés) y un tipo de letra igual que Arial para los PDF
RUN apt-get update \
 && apt-get install -y --no-install-recommends \
      ocrmypdf tesseract-ocr-spa tesseract-ocr-eng ghostscript fonts-liberation fonts-dejavu-core \
 && rm -rf /var/lib/apt/lists/*

# Cliente de Docker: solo lo usa el contenedor «ordenes», el único con acceso al socket
COPY --from=docker:29-cli /usr/local/bin/docker /usr/local/bin/docker

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY config.ejemplo.ini arrancar.sh ./
COPY nominas ./nominas

ENV PYTHONUNBUFFERED=1
EXPOSE 5050
ENTRYPOINT ["sh", "/app/arrancar.sh"]
CMD ["panel"]
