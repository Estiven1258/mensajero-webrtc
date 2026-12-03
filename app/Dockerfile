# Imagen del nodo: servidor de señalización + interfaz web (Node.js 22 sobre Alpine).
FROM node:22-alpine

ENV NODE_ENV=production
WORKDIR /app

# 1) Primero solo los manifiestos: Docker reutiliza esta capa en caché si las dependencias no cambian.
COPY package.json package-lock.json ./
RUN npm ci --omit=dev

# 2) Luego el código (cambia seguido, por eso va después).
COPY src ./src
COPY public ./public
COPY scripts ./scripts

# 3) Seguridad: no correr como root.
USER node

EXPOSE 3000
HEALTHCHECK --interval=10s --timeout=3s --start-period=5s --retries=5 \
  CMD node -e "fetch('http://127.0.0.1:3000/health').then(r=>process.exit(r.ok?0:1)).catch(()=>process.exit(1))"

CMD ["node", "src/server.js"]
