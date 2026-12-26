import { useEffect, useRef } from 'react'
import { Loader2, MessageSquareText } from 'lucide-react'
import { useLanguage } from '../../contexts/LanguageContext'
import ChatMessage from './ChatMessage'

export default function ChatWindow({
  messages,
  isLoading,
  starterQuestions,
  onSelectStarter,
  speechState,
  onSpeak,
  onStop,
}) {
  const { t } = useLanguage()
  const bottomRef = useRef(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, isLoading])

  if (!messages.length) {
    return (
      <div className="flex-1 overflow-y-auto px-4 sm:px-6 py-8 flex flex-col items-center justify-center text-center">
        <span className="inline-flex h-14 w-14 items-center justify-center rounded-2xl bg-[#DCFCE7] text-[#166534] mb-4">
          <MessageSquareText className="h-7 w-7" />
        </span>
        <h2 className="text-lg font-bold text-gray-900">{t.chatbot.title}</h2>
        <p className="mt-1 text-sm text-gray-600 max-w-md">{t.chatbot.starterHeading}</p>

        <div className="mt-6 grid grid-cols-1 sm:grid-cols-2 gap-2.5 w-full max-w-2xl">
          {starterQuestions.map((question, idx) => (
            <button
              key={idx}
              type="button"
              onClick={() => onSelectStarter(question)}
              className="rounded-xl border border-[#E5E7EB] bg-white px-4 py-3 text-left text-sm font-medium text-gray-800 hover:border-[#166534]/50 hover:bg-[#F0FDF4] transition-colors cursor-pointer"
            >
              {question}
            </button>
          ))}
        </div>
      </div>
    )
  }

  return (
    <div className="flex-1 overflow-y-auto px-4 sm:px-6 py-5 space-y-4">
      {messages.map((msg) => (
        <ChatMessage
          key={msg.id}
          message={msg}
          speechState={speechState}
          onSpeak={onSpeak}
          onStop={onStop}
        />
      ))}

      {isLoading && (
        <div className="flex items-center gap-2.5 text-sm text-gray-600 pl-11">
          <Loader2 className="h-4 w-4 animate-spin text-[#166534]" />
          <span>{t.common.thinking}</span>
        </div>
      )}

      <div ref={bottomRef} />
    </div>
  )
}
