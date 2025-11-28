import { Terminal, Cpu, Sparkles } from 'lucide-react'
import { useRef, useEffect } from 'react'

export function AgentWorkspace({ tokenStream }) {
    const streamEndRef = useRef(null)

    // Auto-scroll to bottom when new tokens arrive
    useEffect(() => {
        if (streamEndRef.current && tokenStream.length > 0) {
            streamEndRef.current.scrollIntoView({ behavior: 'smooth', block: 'end' })
        }
    }, [tokenStream])

    // Extract content within <think> tags
    const getThinkContent = () => {
        const fullText = tokenStream.map(t => t.content).join('')
        const thinkMatch = fullText.match(/<think>([\s\S]*?)(?:<\/think>|$)/g)

        if (thinkMatch) {
            return thinkMatch.map(m => m.replace(/<\/?think>/g, '')).join('\n\n')
        }

        // Fallback: if no think tags, show full text (or maybe nothing if we want to be strict)
        // For now, let's show full text if it's short, or a placeholder if it's just starting
        if (fullText.length < 50) return fullText

        // If we have a lot of text but no think tags, it might be the answer generation phase
        // In that case, we might want to show nothing or a specific message
        return fullText
    }

    const content = getThinkContent()

    return (
        <div className="flex flex-col gap-4">
            <div className="flex items-center justify-between px-1">
                <div className="flex items-center gap-2">
                    <Cpu className="w-4 h-4 text-indigo-400" />
                    <h3 className="text-sm font-semibold text-slate-200 tracking-wider uppercase">Agent Theater</h3>
                </div>
                <div className="flex items-center gap-2 text-xs text-slate-500">
                    <span className="relative flex h-2 w-2">
                        <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-indigo-400 opacity-75"></span>
                        <span className="relative inline-flex rounded-full h-2 w-2 bg-indigo-500"></span>
                    </span>
                    Thinking Process
                </div>
            </div>

            <div className="relative group">
                <div className="absolute -inset-0.5 bg-gradient-to-r from-indigo-500 to-purple-600 rounded-2xl opacity-20 group-hover:opacity-40 transition duration-500 blur"></div>
                <div className="relative h-64 overflow-y-auto custom-scrollbar rounded-2xl bg-slate-950/80 backdrop-blur-xl border border-white/10 p-6 font-mono text-sm text-indigo-200/90 shadow-2xl">
                    {content ? (
                        <div className="whitespace-pre-wrap leading-relaxed">
                            {content}
                            <span className="inline-block w-2 h-4 ml-1 align-middle bg-indigo-500 animate-pulse" />
                            <div ref={streamEndRef} />
                        </div>
                    ) : (
                        <div className="h-full flex flex-col items-center justify-center text-slate-600 gap-3">
                            <Sparkles className="w-8 h-8 opacity-20" />
                            <p className="text-center italic">
                                Waiting for agent thoughts...
                            </p>
                        </div>
                    )}
                </div>
            </div>
        </div>
    )
}
