FROM node:24-alpine AS web
WORKDIR /web
COPY web/package*.json ./
RUN npm ci
COPY web .
RUN npm run build

FROM python:3.13-slim
WORKDIR /app
COPY server/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY proto proto
COPY server .
RUN python -m grpc_tools.protoc -I proto --python_out=. --grpc_python_out=. proto/edge.proto
COPY docs/runbooks /app/runbooks
COPY --from=web /web/dist /app/web
ENV RUNBOOKS=/app/runbooks
USER nobody
CMD ["python", "api.py"]
