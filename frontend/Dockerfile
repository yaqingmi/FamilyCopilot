# Build stage
FROM node:20-alpine AS build

WORKDIR /app

COPY package.json package-lock.json* ./
RUN npm install

COPY . .
RUN npm run build

# Serve stage
FROM nginx:1.27-alpine

# Backend upstream is injected at runtime via envsubst on the template.
# Defaults match the local docker-compose service names.
ENV BACKEND_URL=http://backend:8000 \
    BACKEND_HOST=backend \
    NGINX_ENVSUBST_FILTER=BACKEND_

COPY default.conf.template /etc/nginx/templates/default.conf.template
COPY --from=build /app/dist /usr/share/nginx/html

EXPOSE 80

CMD ["nginx", "-g", "daemon off;"]
