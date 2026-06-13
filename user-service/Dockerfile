FROM python:3.10-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --default-timeout=1000 --no-cache-dir -r requirements.txt
COPY . .
RUN chmod +x entrypoint.sh && sed -i 's/\r$//' entrypoint.sh
ENV PORT=8005
CMD ["bash", "entrypoint.sh"]
