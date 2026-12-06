# Web de DiagnostIA.
#  - target "dev": servidor de Vite (puerto 5173, proxy /api -> api:8000).
#  - target "prod": Caddy sirve dist/, redirige /api a la API y pone HTTPS (ver Caddyfile).
FROM node:22-alpine AS base
WORKDIR /app
COPY package.json package-lock.json* ./
RUN npm ci --no-audit --no-fund

FROM base AS dev
COPY . .
EXPOSE 5173
CMD ["npm", "run", "dev", "--", "--host"]

FROM base AS build
COPY . .
RUN npm run build

FROM caddy:2.10.0-alpine AS prod
COPY Caddyfile /etc/caddy/Caddyfile
COPY --from=build /app/dist /srv
EXPOSE 80 443
