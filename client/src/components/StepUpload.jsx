import { useState, useRef } from 'react'
import axios from 'axios'

const SIDES = [
  { key: 'front', label: 'צד קדמי', icon: '🪪', desc: 'הצד עם התמונה והשם' },
  { key: 'back',  label: 'צד אחורי', icon: '📄', desc: 'הצד עם הכתובת' },
  { key: 'appendix', label: 'ספח', icon: '📋', desc: 'ספח עם הכתובת המלאה (אם יש)' },
]

export default function StepUpload({ agent, onDone }) {
  const [images, setImages] = useState({ front: null, back: null, appendix: null })
  const [previews, setPreviews] = useState({ front: null, back: null, appendix: null })
  const [uploading, setUploading] = useState(false)
  const [error, setError] = useState(null)
  const fileRefs = { front: useRef(), back: useRef(), appendix: useRef() }

  const handleFile = (key, file) => {
    if (!file) return
    setImages(prev => ({ ...prev, [key]: file }))
    setPreviews(prev => ({ ...prev, [key]: URL.createObjectURL(file) }))
  }

  const handleSubmit = async () => {
    if (!images.front || !images.back) {
      setError('יש להעלות לפחות את הצד הקדמי והאחורי של תעודת הזהות')
      return
    }
    setError(null)
    setUploading(true)
    try {
      const fd = new FormData()
      fd.append('agent_slug', agent.slug)
      if (images.front) fd.append('front', images.front)
      if (images.back) fd.append('back', images.back)
      if (images.appendix) fd.append('appendix', images.appendix)

      const { data } = await axios.post('/api/submissions/ocr', fd, {
        headers: { 'Content-Type': 'multipart/form-data' }
      })
      onDone(data.fields, data.submission_id)
    } catch (e) {
      setError('שגיאה בקריאת התמונה. נסה שנית.')
    } finally {
      setUploading(false)
    }
  }

  return (
    <div>
      <h2 className="text-xl font-bold text-gray-900 mb-2">העלאת תעודת זהות</h2>
      <p className="text-gray-500 mb-6 text-sm">נקרא את הפרטים אוטומטית מהתמונות</p>

      <div className="space-y-4">
        {SIDES.map(({ key, label, icon, desc }) => (
          <div key={key}
            onClick={() => fileRefs[key].current.click()}
            className={`border-2 border-dashed rounded-2xl p-4 cursor-pointer transition-all
              ${previews[key] ? 'border-blue-400 bg-blue-50' : 'border-gray-300 hover:border-blue-400 hover:bg-blue-50'}`}>
            <input
              ref={fileRefs[key]}
              type="file"
              accept="image/*"
              capture="environment"
              className="hidden"
              onChange={e => handleFile(key, e.target.files[0])}
            />
            {previews[key] ? (
              <div className="flex items-center gap-3">
                <img src={previews[key]} className="h-16 w-24 object-cover rounded-lg" alt={label} />
                <div>
                  <p className="font-medium text-blue-700">{label} ✓</p>
                  <p className="text-xs text-blue-500">לחץ להחלפה</p>
                </div>
              </div>
            ) : (
              <div className="flex items-center gap-3">
                <span className="text-4xl">{icon}</span>
                <div>
                  <p className="font-medium text-gray-700">{label}</p>
                  <p className="text-xs text-gray-400">{desc}</p>
                  <p className="text-xs text-blue-500 mt-1">לחץ לצילום / העלאה</p>
                </div>
              </div>
            )}
          </div>
        ))}
      </div>

      {error && <p className="mt-4 text-red-600 text-sm text-center">{error}</p>}

      <button
        onClick={handleSubmit}
        disabled={uploading || !images.front}
        className="mt-6 w-full bg-blue-600 text-white py-4 rounded-2xl font-bold text-lg
          disabled:opacity-40 disabled:cursor-not-allowed hover:bg-blue-700 transition-all active:scale-95">
        {uploading ? (
          <span className="flex items-center justify-center gap-2">
            <div className="w-5 h-5 border-2 border-white border-t-transparent rounded-full animate-spin" />
            קורא פרטים...
          </span>
        ) : 'המשך →'}
      </button>
    </div>
  )
}
