# =============================================================================
# VentureVerse Frontend — Multi-Stage Production Dockerfile (Vite + Nginx)
# =============================================================================

# Stage 1: Build React 19 + TypeScript + Three.js production bundle
FROM node:22-alpine AS builder

WORKDIR /app

COPY package.json package-lock.json ./
RUN npm ci --no-audit --no-fund

COPY index.html tsconfig.json vite.config.ts ./
COPY src ./src

# Non-secret API base URL (proxied through Nginx to FastAPI backend)
ARG VITE_API_BASE_URL=/api/v1
ENV VITE_API_BASE_URL=${VITE_API_BASE_URL}

RUN npm run build

# Stage 2: Non-root Nginx static server + API reverse proxy (maintained Alpine base)
FROM nginx:stable-alpine AS runtime

ARG APP_VERSION=1.0.0
LABEL org.opencontainers.image.title="VentureVerse Frontend Web" \
      org.opencontainers.image.description="React 19 + Three.js SPA served via non-root Nginx" \
      org.opencontainers.image.version="${APP_VERSION}" \
      org.opencontainers.image.vendor="VentureVerse"

# Apply latest Alpine security patches and configure Nginx for unprivileged execution on port 8080
RUN apk update && apk upgrade --no-cache && \
    sed -i 's|pid .*;|pid /tmp/nginx.pid;|g' /etc/nginx/nginx.conf && \
    sed -i '/^user /d' /etc/nginx/nginx.conf && \
    chown -R nginx:nginx /var/cache/nginx /var/log/nginx /etc/nginx/conf.d

COPY --chown=nginx:nginx nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=builder --chown=nginx:nginx /app/dist /usr/share/nginx/html

USER nginx

EXPOSE 8080

HEALTHCHECK --interval=15s --timeout=5s --start-period=10s --retries=3 \
  CMD wget -qO- http://127.0.0.1:8080/nginx-health | grep -q ok || exit 1

CMD ["nginx", "-g", "daemon off;"]
