import { useRef, useState } from 'react'
import SignatureCanvas from 'react-signature-canvas'
import axios from 'axios'

export default function StepSign({ agent, submissionId, formData, onDone }) {
  const sigRef = useRef()
  const [signed, setSigned] = useState(false)
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState(null)

  const handleClear = () => {
    sigRef.current.clear()
    setSigned(false)
  }

  const handleSubmit = async () => {
    if (!signed || sigRef.current.isEmpty()) {
      setError('יש לחתום לפני השליחה')
      return
    }
    setError(null)
    setSubmitting(true)
    try {
      const signatureDataUrl = sigRef.current.toDataURL('image/png')
      await axios.post(`/api/submissions/${submissionId}/sign`, {
        signature: signatureDataUrl
      })
      onDone()
    } catch {
      setError('שגיאה בשליחה. נסה שנית.')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div>
      <h2 className="text-xl font-bold text-gray-900 mb-2">חתימה</h2>
      <p className="text-gray-500 text-sm mb-6">
        חתום/י בתיבה למטה באצבעך לאישור הטפסים
      </p>

      <div className="border-2 border-gray-300 rounded-2xl overflow-hidden bg-white">
        <SignatureCanvas
          ref={sigRef}
          penColor="#1e40af"
          canvasProps={{
            className: 'w-full',
            style: { height: 200, touchAction: 'none' }
          }}
          onEnd={() => setSigned(true)}
        />
        <div className="border-t border-gray-200 px-4 py-2 flex justify-between items-center bg-gray-50">
          <span className="text-xs text-gray-400">חתום/י כאן</span>
          <button onClick={handleClear} className="text-xs text-blue-600 hover:underline">נקה</button>
        </div>
      </div>

      <div className="mt-4 bg-yellow-50 border border-yellow-200 rounded-xl p-3">
        <p className="text-xs text-yellow-800">
          בחתימתי אני מאשר/ת את נכונות הפרטים ומסכים/ה להצטרף לקרן ההשתלמות דרך {agent?.first_name} {agent?.last_name}.
        </p>
      </div>

      {error && <p className="mt-3 text-red-600 text-sm">{error}</p>}

      <button
        onClick={handleSubmit}
        disabled={submitting || !signed}
        className="mt-6 w-full bg-green-600 text-white py-4 rounded-2xl font-bold text-lg
          disabled:opacity-40 hover:bg-green-700 transition-all active:scale-95">
        {submitting ? (
          <span className="flex items-center justify-center gap-2">
            <div className="w-5 h-5 border-2 border-white border-t-transparent rounded-full animate-spin" />
            שולח טפסים...
          </span>
        ) : 'שלח טפסים ✓'}
      </button>
    </div>
  )
}
