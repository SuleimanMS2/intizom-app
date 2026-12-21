# 1) Vue ilovasini yig'ish
FROM node:20-alpine AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY . .
# API shu domenning o'zida (/api) — nginx backend'ga yo'naltiradi
ENV VITE_API_URL=""
RUN npm run build

# 2) Statik saytni nginx bilan berish
FROM nginx:1.27-alpine
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist /usr/share/nginx/html
EXPOSE 80
HEALTHCHECK --interval=30s --timeout=5s --retries=3 CMD wget -qO- http://127.0.0.1/healthz || exit 1
