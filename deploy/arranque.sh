#!/bin/sh
# Arranque del contenedor en la nube.
# Con DATABASE_URL los datos viven en Postgres y la carpeta ML_DATA_DIR solo aloja la bóveda y
# el material del servidor. Sin DATABASE_URL (Docker local con volumen) la carpeta es el
# almacén: llega vacía la primera vez y se siembra una sola vez con los datos de la imagen.
set -e

DATOS="${ML_DATA_DIR:-/app/data}"
MARCA="$DATOS/.sembrado"

# La imagen corre sin root (uid 10001): un volumen creado por una versión anterior puede ser de
# root. Se avisa con la orden exacta en lugar de fallar más tarde con un error confuso. Se
# comprueban la carpeta de datos, sus subcarpetas y la de notas (RUTA_OBSIDIAN), si se definió.
no_escribible() {
    echo "ERROR: el usuario $(id -u) no puede escribir en $1." >&2
    echo "Si el volumen viene de una versión anterior de la imagen (que corría como root)," >&2
    echo "dáselo al usuario 10001 una sola vez, por ejemplo:" >&2
    echo "  docker run --rm -u 0 -v <volumen>:$1 --entrypoint chown <imagen> -R 10001:10001 $1" >&2
    exit 1
}
for carpeta in "$DATOS" "$DATOS/boveda" "$DATOS/material" ${RUTA_OBSIDIAN:+"$RUTA_OBSIDIAN"}; do
    mkdir -p "$carpeta" 2>/dev/null || no_escribible "$carpeta"
    [ -w "$carpeta" ] || no_escribible "$carpeta"
done

if [ -z "$DATABASE_URL" ] && [ ! -f "$MARCA" ]; then
    cp -rn /app/semilla/. "$DATOS"/
    date -u +"%Y-%m-%dT%H:%M:%SZ" > "$MARCA"
    echo "Carpeta de datos sembrada en $DATOS"
fi

exec ml-web
