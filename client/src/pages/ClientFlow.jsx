import { useState, useEffect } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import axios from 'axios'
import StepUpload from '../components/StepUpload.jsx'
import StepForm from '../components/StepForm.jsx'
import StepSign from '../components/StepSign.jsx'
import AgentHeader from '../components/AgentHeader.jsx'
import ProgressBar from '../components/ProgressBar.jsx'

const STEPS = ['העלאת תעודת זהות', 'פרטים אישיים', 'חתימה']

export default function ClientFlow() {
  const { agentSlug } = useParams()
  const navigate = useNavigate()
  const [agent, setAgent] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [step, setStep] = useState(0)
  const [submissionId, setSubmissionId] = useState(null)
  const [ocrData, setOcrData] = useState({})
  const [formData, setFormData] = useState({})

  useEffect(() => {
    axios.get(`/api/agents/${agentSlug}`)
      .then(r => { setAgent(r.data); setLoading(false) })
      .catch(() => { setError('הקישור אינו תקין. פנה לסוכן שלך.'); setLoading(false) })
  }, [agentSlug])

  if (loading) return (
    <div className="flex items-center justify-center min-h-screen">
      <div className="text-center">
        <div className="w-12 h-12 border-4 border-blue-600 border-t-transparent rounded-full animate-spin mx-auto mb-4" />
        <p className="text-gray-500 text-lg">טוען...</p>
      </div>
    </div>
  )

  if (error) return (
    <div className="flex items-center justify-center min-h-screen px-4">
      <div className="text-center">
        <div className="text-5xl mb-4">❌</div>
        <p className="text-gray-700 text-lg">{error}</p>
      </div>
    </div>
  )

  const handleOcrDone = (data, subId) => {
    setOcrData(data)
    setSubmissionId(subId)
    setStep(1)
  }

  const handleFormDone = (data) => {
    setFormData(data)
    setStep(2)
  }

  const handleSignDone = () => {
    navigate(`/${agentSlug}/thankyou`)
  }

  return (
    <div className="max-w-lg mx-auto px-4 py-6">
      <AgentHeader agent={agent} />
      <ProgressBar steps={STEPS} current={step} />

      <div className="mt-6">
        {step === 0 && (
          <StepUpload agent={agent} onDone={handleOcrDone} />
        )}
        {step === 1 && (
          <StepForm
            agent={agent}
            submissionId={submissionId}
            prefill={ocrData}
            onDone={handleFormDone}
          />
        )}
        {step === 2 && (
          <StepSign
            agent={agent}
            submissionId={submissionId}
            formData={formData}
            onDone={handleSignDone}
          />
        )}
      </div>
    </div>
  )
}
