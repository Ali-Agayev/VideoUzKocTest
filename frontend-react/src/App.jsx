import React, { useEffect } from 'react'
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import Layout from './components/Layout'
import Dashboard from './components/Dashboard'
import ProcessingRoom from './components/ProcessingRoom'
import History from './components/History'
import { GenerationProvider } from './context/GenerationContext'

export default function App() {
  // Keep-alive ping to prevent Render free tier cold start
  useEffect(() => {
    const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'

    const pingBackend = async () => {
      try {
        await fetch(`${API_URL}/health`)
        console.log('[Keep-Alive] Backend pinged successfully')
      } catch (error) {
        console.log('[Keep-Alive] Ping failed:', error.message)
      }
    }

    // Ping immediately on load
    pingBackend()

    // Then ping every 10 minutes
    const interval = setInterval(pingBackend, 10 * 60 * 1000)

    return () => clearInterval(interval)
  }, [])


  return (
    <BrowserRouter>
      <GenerationProvider>
        <Routes>
          {/* Routes */}
          <Route path="/" element={<Layout />}>
            <Route index element={<Navigate to="/dashboard" replace />} />
            <Route path="dashboard" element={<Dashboard />} />
            <Route path="history" element={<History />} />
            <Route path="processing/:jobId" element={<ProcessingRoom />} />
          </Route>

          {/* 404 */}
          <Route path="*" element={<Navigate to="/dashboard" replace />} />
        </Routes>
      </GenerationProvider>
    </BrowserRouter>
  )
}
