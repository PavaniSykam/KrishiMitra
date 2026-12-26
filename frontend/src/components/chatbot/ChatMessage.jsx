import { Bot, User } from 'lucide-react'
import SpeechOutput from '../voice/SpeechOutput'

export default function ChatMessage({
  message,
  speechState,
  onSpeak,
  onStop,
}) {
  const isUser = message.role === 'user'
  const sources = Array.isArray(message.sources) ? message.sources : []

  return (
    <div className={`flex items-start gap-3 ${isUser ? 'justify-end' : 'justify-start'}`}>
      {!isUser && (
        <span className="inline-flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-[#E9F2EC] text-[#1B4332] mt-0.5">
          <Bot className="h-4 w-4" />
        </span>
      )}

      <div
        className={`max-w-[85%] sm:max-w-[75%] rounded-2xl px-4 py-3 border ${
          isUser
            ? 'bg-[#1B4332] text-white border-[#1B4332] rounded-tr-sm'
            : 'bg-white text-gray-900 border-[#E5E7E0] shadow-xs rounded-tl-sm'
        }`}
      >
        <p className="text-sm leading-relaxed whitespace-pre-wrap">{message.text}</p>

        {!isUser && sources.length > 0 && (
          <div className="mt-2.5 flex flex-wrap gap-1.5" aria-label="Sources">
            {sources.map((src, idx) => (
              <span
                key={`${src}-${idx}`}
                className="inline-flex items-center rounded-full border border-[#E5E7EB] bg-[#F8FAF7] px-2.5 py-0.5 text-[11px] font-medium text-gray-600"
              >
                {src}
              </span>
            ))}
          </div>
        )}

        {!isUser && (
          <div className="mt-2.5 pt-2 border-t border-[#E5E7EB]/70 flex items-center justify-between gap-2">
            <SpeechOutput
              text={message.text}
              messageId={message.id}
              isSpeaking={speechState.isSpeaking}
              activeId={speechState.activeId}
              isSupported={speechState.isSupported}
              onSpeak={onSpeak}
              onStop={onStop}
            />
          </div>
        )}
      </div>

      {isUser && (
        <span className="inline-flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-[#1B4332] text-white mt-0.5">
          <User className="h-4 w-4" />
        </span>
      )}
    </div>
  )
}
