# syntax=docker/dockerfile:1

# Build stage: Node is needed only to build; the served image has none of it.
FROM node:24-slim AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN --mount=type=cache,target=/root/.npm npm ci
COPY index.html tsconfig.json vite.config.ts ./
COPY src ./src
RUN npm run build

FROM nginx:1.29-alpine
# Asks the image to read the network's DNS server into NGINX_LOCAL_RESOLVERS (see nginx.conf.template).
ENV NGINX_ENTRYPOINT_LOCAL_RESOLVERS=1
# The image fills in ${...} variables when it starts, then serves the result as default.conf.
COPY nginx.conf.template /etc/nginx/templates/default.conf.template
COPY --from=build /app/dist /usr/share/nginx/html
