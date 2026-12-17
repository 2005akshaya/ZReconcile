import React from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter } from 'react-router-dom'
import App from './App'
import './styles.css'
import { AccessGate } from './pages/Accounts'
import { api, identity, signOut } from './services/api'

api.interceptors.response.use(response => response, error => {
  if (error.response?.status === 401 && identity && error.config.url !== '/auth/logout') signOut()
  return Promise.reject(error)
})

createRoot(document.getElementById('root')).render(<React.StrictMode><BrowserRouter><AccessGate><App /></AccessGate></BrowserRouter></React.StrictMode>)
import './mobile.css'
