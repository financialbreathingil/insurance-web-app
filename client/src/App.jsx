import { Routes, Route } from 'react-router-dom'
import ClientFlow from './pages/ClientFlow.jsx'
import AgentDashboard from './pages/AgentDashboard.jsx'
import ThankYou from './pages/ThankYou.jsx'
import NotFound from './pages/NotFound.jsx'

export default function App() {
  return (
    <div dir="rtl" className="min-h-screen bg-gray-50" style={{ fontFamily: "'Segoe UI', Arial, sans-serif" }}>
      <Routes>
        <Route path="/:agentSlug" element={<ClientFlow />} />
        <Route path="/:agentSlug/dashboard" element={<AgentDashboard />} />
        <Route path="/:agentSlug/thankyou" element={<ThankYou />} />
        <Route path="*" element={<NotFound />} />
      </Routes>
    </div>
  )
}
