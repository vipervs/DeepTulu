import { Activity, CheckCircle2, Circle, Clock, AlertCircle } from 'lucide-react'
import { useEffect, useRef } from 'react'

export function InsightSidebar({ insights, rubrics }) {
    const scrollRef = useRef(null)

    // Auto-scroll to bottom when new insights arrive
    useEffect(() => {
        if (scrollRef.current) {
            scrollRef.current.scrollTop = scrollRef.current.scrollHeight
        }
    }, [insights])

    return (
        <div className="h-full flex flex-col gap-6">
            {/* Live Feed Section */}
            <div className="flex-1 flex flex-col min-h-0">
                <div className="flex items-center gap-2 mb-4 px-2">
                    <Activity className="w-4 h-4 text-emerald-400" />
                    <h3 className="text-sm font-semibold text-slate-200 tracking-wider uppercase">Live Feed</h3>
                </div>

                <div
                    ref={scrollRef}
                    className="flex-1 overflow-y-auto custom-scrollbar pr-2 space-y-3"
                >
                    {insights.length === 0 ? (
                        <div className="text-center py-10 text-slate-500 text-sm italic">
                            Waiting for activity...
                        </div>
                    ) : (
                        <ul className="flex flex-col gap-3 pb-4">
                            {insights.map((event) => (
                                <li key={event.id} className="group relative pl-4 border-l-2 border-slate-800 hover:border-slate-600 transition-colors">
                                    <div className="absolute -left-[5px] top-2 h-2.5 w-2.5 rounded-full bg-slate-900 border-2 border-slate-700 group-hover:border-emerald-500 transition-colors" />

                                    <div className="flex flex-col gap-1">
                                        <span className="text-xs font-medium text-emerald-400/80 uppercase tracking-wide">
                                            {event.type}
                                        </span>
                                        <p className="text-sm text-slate-300 leading-relaxed">
                                            {event.message}
                                        </p>
                                        {event.detail && (
                                            <p className="text-xs text-slate-500 font-mono mt-1 line-clamp-2">
                                                {event.detail}
                                            </p>
                                        )}
                                    </div>
                                </li>
                            ))}
                        </ul>
                    )}
                </div>
            </div>
        </div>
    )
}
