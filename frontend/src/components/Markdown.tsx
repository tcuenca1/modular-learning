import ReactMarkdown, { type Options } from 'react-markdown'
import rehypeKatex from 'rehype-katex'
import remarkGfm from 'remark-gfm'
import remarkMath from 'remark-math'
import 'katex/dist/katex.min.css'
import { cn } from '@/lib/utils'

const PLUGINS_REMARK: Options['remarkPlugins'] = [remarkGfm, remarkMath]
const PLUGINS_REHYPE: Options['rehypePlugins'] = [[rehypeKatex, { throwOnError: false, strict: false }]]

/**
 * Texto de una línea (enunciados, opciones) con fórmulas `$...$`, sin estilos de lectura. Parte
 * las palabras largas (direcciones, comandos) para que no desborden en el móvil.
 */
export function TextoConFormulas({ children }: { children: string }) {
  return (
    <span className="texto-partible">
      <ReactMarkdown
        remarkPlugins={PLUGINS_REMARK}
        rehypePlugins={PLUGINS_REHYPE}
        components={{ p: ({ children: contenido }) => <>{contenido}</> }}
      >
        {children}
      </ReactMarkdown>
    </span>
  )
}

/**
 * Markdown de lectura (explicaciones del tutor, guías, respuestas) con tablas, listas de tareas
 * y fórmulas LaTeX: `$...$` en línea y `$$...$$` en bloque, renderizadas con KaTeX.
 */
export function Markdown({ children, className }: { children: string; className?: string }) {
  return (
    <div className={cn('prose max-w-none', className)}>
      <ReactMarkdown
        remarkPlugins={PLUGINS_REMARK}
        rehypePlugins={PLUGINS_REHYPE}
        components={{
          pre({ children: contenido, node: _nodo, ...props }) {
            return (
              <pre
                className="overflow-x-auto rounded-lg border border-slate-800 bg-slate-950 p-4 font-mono text-xs text-slate-100"
                {...props}
              >
                {contenido}
              </pre>
            )
          },
          // Las tablas anchas se desplazan dentro de su caja en lugar de ensanchar la página
          table({ children: contenido, node: _nodo, ...props }) {
            return (
              <div className="tabla-desplazable">
                <table {...props}>{contenido}</table>
              </div>
            )
          },
        }}
      >
        {children}
      </ReactMarkdown>
    </div>
  )
}
