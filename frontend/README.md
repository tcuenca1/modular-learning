# Modular Learning · frontend

Cliente web de Modular Learning: React 19, TypeScript, Tailwind CSS v4 y Vite.

```bash
npm ci           # instala las dependencias
npm run dev      # desarrollo en http://localhost:5173 (proxy a la API en :8000)
npm run build    # compila hacia ../backend/src/modular_learning/apps/api/static/
npm run lint     # oxlint
npm test         # vitest
```

El servidor `ml-web` sirve el resultado de `npm run build`; esa carpeta no se versiona, así que
hay que compilar después de clonar o de cambiar `src/`.

La instalación completa está en el [README principal](../README.md).
