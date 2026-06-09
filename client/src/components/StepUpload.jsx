import { useState, useRef, useEffect } from 'react'
import axios from 'axios'

const SIDES = [
  { key: 'front',    label: 'צד קדמי',  icon: '🪪', desc: 'הצד עם התמונה, השם ומספר הזהות' },
  { key: 'back',     label: 'צד אחורי', icon: '📄', desc: 'הצד עם שמות ההורים והמין' },
  { key: 'appendix', label: 'ספח',      icon: '📋', desc: 'הספח עם הכתובת המלאה' },
]

function compressImage(file, maxDim = 1400, quality = 0.7) {
  return new Promise((resolve, reject) => {
    const img = new Image()
    img.onload = () => {
      const scale = Math.min(1, maxDim / Math.max(img.width, img.height))
      const w = Math.round(img.width * scale), h = Math.round(img.height * scale)
      const canvas = document.createElement('canvas')
      canvas.width = w; canvas.height = h
      canvas.getContext('2d').drawImage(img, 0, 0, w, h)
      canvas.toBlob(b => b ? resolve(b) : reject(new Error('compress failed')), 'image/jpeg', quality)
    }
    img.onerror = reject
    img.src = URL.createObjectURL(file)
  })
}

export default function StepUpload({ agent, onDone }) {
  const DRAFT_KEY = `iddraft_${agent.slug}`
  const [draftId, setDraftId] = useState(null)
  const [uploaded, setUploaded] = useState([])          // sides confirmed saved on server
  const [previews, setPreviews] = useState({})          // local thumbnails (this session)
  const [busy, setBusy] = useState({})                  // per-side spinner
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState(null)
  const [ocrFailed, setOcrFailed] = useState(null)
  const fileRefs = { front: useRef(), back: useRef(), appendix: useRef() }

  // On load, resume any draft already saved on the server
  useEffect(() => {
    const saved = localStorage.getItem(DRAFT_KEY)
    if (!saved) return
    setDraftId(saved)
    axios.get(`/api/submissions/draft/${saved}`)
      .then(({ data }) => setUploaded(data.uploaded_sides || []))
      .catch(() => { localStorage.removeItem(DRAFT_KEY) })
  }, [DRAFT_KEY])

  const handleFile = async (key, file) => {
    if (!file) return
    setError(null)
    setBusy(prev => ({ ...prev, [key]: true }))
    try {
      const isPdf = file.type === 'application/pdf' || file.name.toLowerCase().endsWith('.pdf')
      let blob, previewUrl
      if (isPdf) {
        blob = file
        previewUrl = null
      } else {
        blob = await compressImage(file)
        previewUrl = URL.createObjectURL(blob)
      }
      const fd = new FormData()
      fd.append('agent_slug', agent.slug)
      fd.append('side', key)
      if (draftId) fd.append('draft_id', draftId)
      fd.append('file', blob, `${key}.${isPdf ? 'pdf' : 'jpg'}`)

      const { data } = await axios.post('/api/submissions/draft', fd, { timeout: 60000 })
      setDraftId(data.draft_id)
      localStorage.setItem(DRAFT_KEY, data.draft_id)
      setUploaded(data.uploaded_sides || [])
      setPreviews(prev => ({ ...prev, [key]: { url: previewUrl, isPdf, name: file.name } }))
    } catch (e) {
      setError('שגיאה בשמירת הקובץ. נסה שוב.')
    } finally {
      setBusy(prev => ({ ...prev, [key]: false }))
    }
  }

  const handleSubmit = async () => {
    if (!uploaded.includes('front') || !uploaded.includes('back')) {
      setError('יש להעלות לפחות את הצד הקדמי והאחורי של תעודת הזהות')
      return
    }
    setError(null)
    setSubmitting(true)
    try {
      const { data } = await axios.post(`/api/submissions/draft/${draftId}/run-ocr`, {}, { timeout: 120000 })
      if (data.ocr_ok) {
        localStorage.removeItem(DRAFT_KEY)
        onDone(data.fields, data.submission_id)
      } else {
        // Files uploaded fine, but the AI couldn't read the details — tell the client clearly
        setOcrFailed({ fields: data.fields || {}, submissionId: data.submission_id })
      }
    } catch (e) {
      setError('שגיאה בקריאת התמונות. הקבצים נשמרו — נסה שוב.')
    } finally {
      setSubmitting(false)
    }
  }

  if (submitting) {
    return (
      <div className="flex flex-col items-center justify-center text-center py-20">
        <div className="w-14 h-14 border-4 border-blue-600 border-t-transparent rounded-full animate-spin mb-6" />
        <h2 className="text-xl font-bold text-gray-900 mb-2">קורא את תעודת הזהות…</h2>
        <p className="text-gray-500 text-sm max-w-xs">
          מזהה את הפרטים מהתמונות באמצעות בינה מלאכותית. זה לוקח כמה שניות — אל תסגור את הדף.
        </p>
      </div>
    )
  }

  if (ocrFailed) {
    return (
      <div className="text-center py-10">
        <div className="text-5xl mb-4">😕</div>
        <h2 className="text-xl font-bold text-gray-900 mb-3">לא הצלחנו לקרוא את הפרטים מהתמונה</h2>
        <p className="text-gray-600 text-sm mb-4">
          הקבצים נשמרו, אבל לא הצלחנו לזהות את הפרטים. ייתכן שהתמונה מטושטשת או חתוכה, או שהשירות עמוס כרגע.
        </p>
        <ul className="text-gray-500 text-sm text-right mx-auto max-w-xs mb-6 space-y-1 list-disc list-inside">
          <li>ודא שכל הפרטים בתמונה ברורים וקריאים</li>
          <li>צלם שוב באור טוב, בלי השתקפות</li>
          <li>אפשר גם להמשיך ולמלא את הפרטים ידנית</li>
        </ul>
        <button
          onClick={() => { try { localStorage.removeItem(DRAFT_KEY) } catch { /* ignore */ }; onDone(ocrFailed.fields, ocrFailed.submissionId) }}
          className="w-full bg-blue-600 text-white py-4 rounded-2xl font-bold text-lg mb-3 hover:bg-blue-700 active:scale-95 transition-all">
          המשך למילוי ידני →
        </button>
        <button
          onClick={() => setOcrFailed(null)}
          className="w-full border border-gray-300 text-gray-700 py-3 rounded-2xl font-medium hover:bg-gray-50 transition-all">
          חזרה — צלם שוב
        </button>
      </div>
    )
  }

  return (
    <div>
      <h2 className="text-xl font-bold text-gray-900 mb-2">העלאת תעודת זהות</h2>
      <p className="text-gray-500 mb-6 text-sm">כל קובץ נשמר מיד — גם אם הדף נטען מחדש לא תאבד אותו</p>

      <div className="space-y-4">
        {SIDES.map(({ key, label, icon, desc }) => {
          const isUp = uploaded.includes(key)
          const prev = previews[key]
          return (
            <div key={key}
              onClick={() => !busy[key] && fileRefs[key].current.click()}
              className={`border-2 border-dashed rounded-2xl p-4 cursor-pointer transition-all
                ${isUp ? 'border-green-400 bg-green-50' : 'border-gray-300 hover:border-blue-400 hover:bg-blue-50'}`}>
              <input
                ref={fileRefs[key]}
                type="file"
                accept="image/*,application/pdf"
                className="hidden"
                onChange={e => handleFile(key, e.target.files[0])}
              />
              {busy[key] ? (
                <div className="flex items-center gap-3 text-blue-600">
                  <div className="w-5 h-5 border-2 border-blue-600 border-t-transparent rounded-full animate-spin" />
                  <p className="font-medium">שומר {label}...</p>
                </div>
              ) : isUp ? (
                <div className="flex items-center gap-3">
                  {prev && !prev.isPdf && prev.url ? (
                    <img src={prev.url} className="h-16 w-24 object-cover rounded-lg" alt={label} />
                  ) : (
                    <div className="h-16 w-24 flex items-center justify-center bg-green-100 rounded-lg text-3xl">
                      {prev && prev.isPdf ? '📄' : '✓'}
                    </div>
                  )}
                  <div>
                    <p className="font-medium text-green-700">{label} — נשמר ✓</p>
                    <p className="text-xs text-green-600">לחץ להחלפה</p>
                  </div>
                </div>
              ) : (
                <div className="flex items-center gap-3">
                  <span className="text-4xl">{icon}</span>
                  <div>
                    <p className="font-medium text-gray-700">{label}</p>
                    <p className="text-xs text-gray-400">{desc}</p>
                    <p className="text-xs text-blue-500 mt-1">לחץ לצילום / העלאה (תמונה או PDF)</p>
                  </div>
                </div>
              )}
            </div>
          )
        })}
      </div>

      {error && <p className="mt-4 text-red-600 text-sm text-center">{error}</p>}

      <button
        onClick={handleSubmit}
        disabled={submitting || !uploaded.includes('front') || !uploaded.includes('back')}
        className="mt-6 w-full bg-blue-600 text-white py-4 rounded-2xl font-bold text-lg
          disabled:opacity-40 disabled:cursor-not-allowed hover:bg-blue-700 transition-all active:scale-95">
        {submitting ? (
          <span className="flex items-center justify-center gap-2">
            <div className="w-5 h-5 border-2 border-white border-t-transparent rounded-full animate-spin" />
            קורא פרטים...
          </span>
        ) : 'המשך →'}
      </button>
    </div>
  )
}
