import { useState, useEffect } from 'react'
import axios from 'axios'

const FIELDS = [
  { key: 'first_name',      label: 'שם פרטי',          type: 'text',   required: true },
  { key: 'last_name',       label: 'שם משפחה',          type: 'text',   required: true },
  { key: 'id_number',       label: 'מספר זהות',          type: 'tel',    required: true },
  { key: 'birth_date',      label: 'תאריך לידה',         type: 'text',   placeholder: 'DD/MM/YYYY', required: true },
  { key: 'gender',          label: 'מין',                type: 'select', options: ['זכר', 'נקבה'], required: true },
  { key: 'marital_status',  label: 'מצב משפחתי',         type: 'select', options: ['רווק', 'נשוי', 'גרוש', 'אלמן', 'ידוע בציבור'], required: true },
  { key: 'city',            label: 'עיר מגורים',         type: 'text',   required: true },
  { key: 'street',          label: 'רחוב',               type: 'text',   required: true },
  { key: 'house_number',    label: 'מספר בית',           type: 'text',   required: true },
  { key: 'apartment',       label: 'דירה',               type: 'text',   required: false },
  { key: 'postal_code',     label: 'מיקוד',              type: 'text',   required: false },
  { key: 'mobile',          label: 'טלפון נייד',          type: 'tel',    required: true },
  { key: 'email',           label: 'כתובת מייל',          type: 'email',  required: true },
  { key: 'employment_status', label: 'מעמד תעסוקתי',     type: 'select', options: ['שכיר', 'עצמאי', 'שכיר בעל שליטה', 'עצמאי באמצעות מעסיק'], required: true },
  { key: 'employer_name',   label: 'שם מעסיק',           type: 'text',   required: false },
  { key: 'management_fee',  label: 'דמי ניהול (%)',      type: 'text',   placeholder: '0.5', required: false },
  { key: 'bank_name',       label: 'שם בנק',             type: 'select', required: false, options: [
      'בנק הפועלים (12)', 'בנק לאומי (10)', 'בנק דיסקונט (11)', 'בנק מזרחי טפחות (20)',
      'הבנק הבינלאומי (31)', 'מרכנתיל דיסקונט (17)', 'בנק אגוד (13)', 'בנק ירושלים (54)',
      'בנק יהב (4)', 'בנק מסד (46)', 'וואן זירו (18)', 'בנק אוצר החייל (14)' ] },
  { key: 'bank_branch',     label: 'מספר סניף',          type: 'text',   required: false },
  { key: 'bank_account',    label: 'מספר חשבון',         type: 'text',   required: false },
]

export default function StepForm({ agent, submissionId, prefill, onDone }) {
  const STORE = `form_${submissionId}`
  const [values, setValues] = useState(() => {
    try {
      const saved = JSON.parse(localStorage.getItem(`form_${submissionId}`) || 'null')
      return saved || prefill || {}
    } catch { return prefill || {} }
  })
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState(null)

  // Persist edits as the user types — survives a page reload mid-form
  useEffect(() => {
    try { localStorage.setItem(STORE, JSON.stringify(values)) } catch { /* ignore */ }
  }, [STORE, values])

  const set = (key, val) => setValues(prev => ({ ...prev, [key]: val }))

  const handleSubmit = async (e) => {
    e.preventDefault()
    const missing = FIELDS.filter(f => f.required && !values[f.key])
    if (missing.length) {
      setError(`נא למלא: ${missing.map(f => f.label).join(', ')}`)
      return
    }
    setError(null)
    setSaving(true)
    try {
      await axios.post(`/api/submissions/${submissionId}/form`, { fields: values })
      onDone(values)
    } catch {
      setError('שגיאה בשמירת הפרטים. נסה שנית.')
    } finally {
      setSaving(false)
    }
  }

  return (
    <form onSubmit={handleSubmit}>
      <h2 className="text-xl font-bold text-gray-900 mb-1">פרטים אישיים</h2>
      <p className="text-gray-500 text-sm mb-6">בדוק ועדכן את הפרטים שנקראו מתעודת הזהות</p>

      <div className="space-y-4">
        {FIELDS.map(({ key, label, type, options, placeholder, required }) => (
          <div key={key}>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              {label}{required && <span className="text-red-500 mr-1">*</span>}
            </label>
            {type === 'select' ? (
              <select
                value={values[key] || ''}
                onChange={e => set(key, e.target.value)}
                className="w-full border border-gray-300 rounded-xl px-4 py-3 text-gray-900 bg-white focus:outline-none focus:ring-2 focus:ring-blue-500 text-base">
                <option value="">בחר...</option>
                {options.map(o => <option key={o} value={o}>{o}</option>)}
              </select>
            ) : (
              <input
                type={type}
                value={values[key] || ''}
                onChange={e => set(key, e.target.value)}
                placeholder={placeholder}
                className="w-full border border-gray-300 rounded-xl px-4 py-3 text-gray-900 focus:outline-none focus:ring-2 focus:ring-blue-500 text-base"
              />
            )}
          </div>
        ))}
      </div>

      {error && <p className="mt-4 text-red-600 text-sm">{error}</p>}

      <button
        type="submit"
        disabled={saving}
        className="mt-6 w-full bg-blue-600 text-white py-4 rounded-2xl font-bold text-lg
          disabled:opacity-40 hover:bg-blue-700 transition-all active:scale-95">
        {saving ? 'שומר...' : 'המשך לחתימה →'}
      </button>
    </form>
  )
}
