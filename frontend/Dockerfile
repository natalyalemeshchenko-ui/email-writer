# Локальная разработка: docker compose собирает эту стадию (target: dev).
FROM node:24-slim AS dev

WORKDIR /app

COPY package.json package-lock.json* ./

EXPOSE 5173

CMD ["sh", "-c", "npm install && npm run dev"]

# Сборка статики для сервера.
FROM node:24-slim AS build

WORKDIR /app

COPY package.json package-lock.json ./
RUN npm ci

COPY . .
RUN npm run build

# Образ для Docker Hub. Это последняя стадия, поэтому обычный docker build берёт её.
FROM nginx:1.27-alpine AS prod

COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist /usr/share/nginx/html

EXPOSE 80
