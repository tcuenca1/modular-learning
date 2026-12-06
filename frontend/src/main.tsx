import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
// Fuentes servidas por la propia app (sin pedirlas a Google): cada visitante descarga solo
// los alfabetos que usa la página, gracias a unicode-range
import '@fontsource-variable/fraunces/opsz.css'
import '@fontsource/ibm-plex-sans/400.css'
import '@fontsource/ibm-plex-sans/500.css'
import '@fontsource/ibm-plex-sans/600.css'
import '@fontsource/ibm-plex-mono/400.css'
import '@fontsource/ibm-plex-mono/500.css'
import './index.css'
import { instalarInterceptorEnlacesExternos } from '@/lib/desktop'
import App from './App'

instalarInterceptorEnlacesExternos()

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <App />
  </StrictMode>,
)
