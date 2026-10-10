# ============================================================================
# frontend/Dockerfile — RouteJudge frontend (static build served via Nginx)
# ============================================================================
# Build context is ./frontend (see docker-compose.yml) — keeps this build
# from uploading the rest of the repo (multi-GB model checkpoints, venv).

FROM node:22-alpine AS build
WORKDIR /app
COPY package*.json ./
RUN npm ci
COPY . .

# VITE_API_URL is baked in at build time (Vite inlines import.meta.env.*
# into the bundle) — it must be a URL the *browser* can reach, not a
# Docker-internal service name, since the compiled JS runs client-side.
ARG VITE_API_URL=http://localhost:8000
ENV VITE_API_URL=$VITE_API_URL
RUN npm run build

FROM nginx:1.27-alpine
COPY --from=build /app/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf
EXPOSE 80
