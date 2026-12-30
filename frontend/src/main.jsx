import { createRoot } from 'react-dom/client'
import { BrowserRouter } from 'react-router-dom'
import './style.css' // en premier : les feuilles des écrans la complètent
import App from './App.jsx'

createRoot(document.getElementById('root')).render(
  <BrowserRouter>
    <App />
  </BrowserRouter>,
)
