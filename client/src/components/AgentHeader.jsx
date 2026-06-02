export default function AgentHeader({ agent }) {
  if (!agent) return null
  return (
    <div className="flex items-center gap-4 mb-6 pb-4 border-b border-gray-200">
      {agent.logo_url ? (
        <img src={agent.logo_url} alt="לוגו" className="h-12 w-12 rounded-full object-cover" />
      ) : (
        <div className="h-12 w-12 rounded-full bg-blue-600 flex items-center justify-center text-white font-bold text-xl">
          {agent.first_name?.[0]}{agent.last_name?.[0]}
        </div>
      )}
      <div>
        <p className="font-bold text-gray-900 text-lg">{agent.first_name} {agent.last_name}</p>
        <p className="text-gray-500 text-sm">{agent.agency_name || 'סוכן ביטוח'}</p>
      </div>
    </div>
  )
}
