FROM node:22-slim AS page
WORKDIR /page
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM python:3.13-slim
WORKDIR /app/backend
COPY backend/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/app ./app
COPY --from=page /page/dist /app/frontend/dist
RUN useradd --system haggle
USER haggle
ENV PORT=8000
# One worker, because rounds live in memory. The host's proxy passes on each visitor's address.
CMD ["sh", "-c", "exec uvicorn app.main:app --host 0.0.0.0 --port $PORT --proxy-headers --forwarded-allow-ips='*'"]
