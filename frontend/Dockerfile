# ============================================================
# Frontend — Dockerfile (nginx serving static HTML)
# ============================================================

# nginx:alpine — tiny web server image (~25MB) for serving static files
FROM nginx:alpine

# Remove nginx default page
RUN rm -rf /usr/share/nginx/html/*

# Copy all frontend HTML/CSS/JS files into nginx's serving directory
COPY . /usr/share/nginx/html

# Copy custom nginx config (handles routing)
COPY nginx.conf /etc/nginx/conf.d/default.conf

# Expose port 80 (standard HTTP)
EXPOSE 80

# nginx starts automatically — inherited from base image
