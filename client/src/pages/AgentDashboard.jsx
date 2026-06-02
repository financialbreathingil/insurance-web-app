import { useEffect, useState } from 'react'
import { useParams } from 'react-router-dom'
import axios from 'axios'

const STATUS_LABELS = {
  pending_client:  { label: 'ממתין לחתימת לקוח', color: 'bg-yellow-100 text-yellow-800' },
  pending_agent:   { label: 'ממתין לחתימתך',       color: 'bg-blue-100 text-blue-800' },
  complete:        { label: 'הושלם',                 color: 'bg-green-100 text-green-800' },
}

export default function AgentDashboard() {
  const { agentSlug } = useParams()
  const [submissions, setSubmissions] = useState([])
  const [agent, setAgent] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    Promise.all([
      axios.get(`/api/agents/${agentSlug}`),
      axios.get(`/api/agents/${agentSlug}/submissions`)
    ]).then(([a, s]) => {
      setAgent(a.data)
      setSubmissions(s.data)
      setLoading(false)
    }).catch(() => setLoading(false))
  }, [agentSlug])

  if (loading) return <div className="flex justify-center items-center min-h-screen"><div className="w-8 h-8 border-4 border-blue-600 border-t-transparent rounded-full animate-spin" /></div>

  const pending = submissions.filter(s => s.status === 'pending_agent')

  return (
    <div className="max-w-2xl mx-auto px-4 py-8">
      <div className="mb-8">
        <h1 className="text-2xl font-bold text-gray-900">שלום, {agent?.first_name} 👋</h1>
        <p className="text-gray-500 mt-1">הקישור שלך ללקוחות:</p>
        <div className="mt-2 flex items-center gap-2 bg-gray-100 rounded-xl px-4 py-3">
          <span className="text-blue-600 text-sm font-mono flex-1 truncate">
            {window.location.origin}/{agentSlug}
          </span>
          <button
            onClick={() => navigator.clipboard.writeText(`${window.location.origin}/${agentSlug}`)}
            className="text-xs text-blue-600 font-medium hover:underline whitespace-nowrap">
            העתק
          </button>
        </div>
      </div>

      {pending.length > 0 && (
        <div className="mb-6 bg-blue-50 border border-blue-200 rounded-2xl p-4">
          <p className="font-bold text-blue-800 mb-1">⏳ ממתין לחתימתך ({pending.length})</p>
          <p className="text-blue-600 text-sm">לקוחות שמילאו ואישרו — צריך חתימה שלך</p>
        </div>
      )}

      <h2 className="text-lg font-bold text-gray-900 mb-4">לקוחות ({submissions.length})</h2>

      {submissions.length === 0 ? (
        <div className="text-center py-12 text-gray-400">
          <p className="text-4xl mb-3">📭</p>
          <p>עדיין אין לקוחות. שלח את הקישור שלך!</p>
        </div>
      ) : (
        <div className="space-y-3">
          {submissions.map(s => {
            const st = STATUS_LABELS[s.status] || { label: s.status, color: 'bg-gray-100 text-gray-700' }
            return (
              <div key={s.id} className="bg-white rounded-2xl border border-gray-200 p-4 flex items-center gap-4">
                <div className="flex-1">
                  <p className="font-bold text-gray-900">{s.client_name || 'לקוח חדש'}</p>
                  <p className="text-gray-400 text-xs mt-0.5">{new Date(s.created_at).toLocaleDateString('he-IL')}</p>
                </div>
                <div className="flex flex-col items-end gap-2">
                  <span className={`text-xs font-medium px-2 py-1 rounded-full ${st.color}`}>{st.label}</span>
                  {s.status === 'pending_agent' && (
                    <button
                      onClick={() => window.open(`/api/submissions/${s.id}/sign-agent`, '_blank')}
                      className="text-xs bg-blue-600 text-white px-3 py-1 rounded-full hover:bg-blue-700">
                      חתום ושלח
                    </button>
                  )}
                  {s.status === 'complete' && (
                    <button
                      onClick={() => window.open(`/api/submissions/${s.id}/pdfs`, '_blank')}
                      className="text-xs text-blue-600 hover:underline">
                      הורד PDF
                    </button>
                  )}
                </div>
              </div>
            )
          })}
        </div>
      )}
    </div>
  )
}
