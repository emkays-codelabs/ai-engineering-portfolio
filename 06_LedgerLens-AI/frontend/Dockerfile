# LedgerLens AI frontend: build with Node, serve static files with nginx (SPA fallback).
# Build context is ./frontend (see docker-compose.yml).
FROM node:22-alpine AS build
WORKDIR /app
COPY package.json package-lock.json .npmrc ./
RUN npm ci
# The API address is baked in at build time (the browser calls it directly).
ARG VITE_API_URL=http://127.0.0.1:8001
ENV VITE_API_URL=$VITE_API_URL
COPY . ./
RUN npm run build

FROM nginx:1.27-alpine
RUN printf 'server {\n  listen 80;\n  root /usr/share/nginx/html;\n  index index.html;\n  add_header X-Content-Type-Options nosniff always;\n  add_header X-Frame-Options DENY always;\n  add_header Referrer-Policy no-referrer always;\n  location / { try_files $uri $uri/ /index.html; }\n}\n' > /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist /usr/share/nginx/html
EXPOSE 80
