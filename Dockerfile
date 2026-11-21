# ==========================================
# Etapa 1: Compilación del Frontend (React + Tailwind v4 + Vite)
# ==========================================
FROM node:26-alpine AS frontend-builder
WORKDIR /app/frontend

# Instalar dependencias usando lockfile para builds deterministas
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci

# Copiar código fuente del frontend y compilar hacia static/
COPY frontend/ ./
RUN npm run build

# ==========================================
# Etapa 2: Imagen de Producción (Python + FastAPI)
# ==========================================
FROM python:3.15-slim AS runner
WORKDIR /app

# Instalar dependencias de sistema mínimas para comprobación de salud
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Usuario sin privilegios que ejecuta el servidor (uid/gid fijos: 10001). Si alguien aprovechara
# un fallo de la app, no tendría permisos de root dentro del contenedor.
RUN groupadd --system --gid 10001 app \
    && useradd --system --uid 10001 --gid app --home-dir /home/app --create-home \
       --shell /usr/sbin/nologin app

# Capa de dependencias: solo depende de pyproject.toml, así que un cambio de código no vuelve a
# instalarlas (es lo más lento del build). Se extraen del propio manifiesto para no duplicarlas.
COPY backend/pyproject.toml backend/README.md ./backend/
RUN python - <<'PY' > /tmp/requisitos.txt
import tomllib
p = tomllib.load(open("backend/pyproject.toml", "rb"))["project"]
print("\n".join(p["dependencies"] + p["optional-dependencies"]["web"] + p["optional-dependencies"]["nube"]))
PY
RUN pip install --no-cache-dir -r /tmp/requisitos.txt

# Código de la aplicación (sin dependencias: ya están) y el bundle web de la etapa anterior
COPY backend/src/ ./backend/src/
COPY --from=frontend-builder /app/backend/src/modular_learning/apps/api/static ./backend/src/modular_learning/apps/api/static
RUN pip install --no-cache-dir --no-deps "./backend"

# Datos iniciales (solo los ejemplos, nunca los datos reales): con DATABASE_URL se cargan en la
# cuenta de administrador; sin ella (modo archivos) deploy/arranque.sh los copia a ML_DATA_DIR
COPY data/examples/ ./semilla/
COPY deploy/arranque.sh /usr/local/bin/arranque
RUN sed -i 's/\r$//' /usr/local/bin/arranque && chmod +x /usr/local/bin/arranque

# Carpetas en las que escribe la app, del usuario `app`. Un volumen con nombre nuevo hereda estos
# permisos al montarse; uno creado por una versión anterior (como root) hay que pasarlo a 10001
# una vez (ver docs/DESPLIEGUE.md). El código y los ejemplos quedan de root: la app no los cambia.
RUN mkdir -p /app/data/boveda /app/data/material /app/boveda \
    && chown -R app:app /app/data /app/boveda

# Variables de entorno para despliegue en la nube; ML_REQUIERE_ACCESO activa el usuario y
# la contraseña (ML_USUARIO, ML_CONTRASENA), que se definen en la plataforma
ENV PYTHONUNBUFFERED=1 \
    WEB_HOST=0.0.0.0 \
    WEB_PORT=8000 \
    ML_DATA_DIR=/app/data \
    ML_REQUIERE_ACCESO=1

# Puerto por defecto
EXPOSE 8000

# Comprobación de salud HTTP automática
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD curl -f http://127.0.0.1:${PORT:-8000}/api/salud || exit 1

# Sin root a partir de aquí (numérico para que los orquestadores puedan comprobarlo)
USER 10001:10001

# Preparar la carpeta de datos y lanzar el servidor FastAPI
CMD ["arranque"]
