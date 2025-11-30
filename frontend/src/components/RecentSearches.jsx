import { History, Search, ArrowRight, Clock, Trash2 } from 'lucide-react'

export function RecentSearches({ history, onSelect, onDelete }) {
    return (
        <div className="flex flex-col gap-4">
            <div className="flex items-center gap-2 px-2">
                <History className="w-4 h-4 text-slate-400" />
                <h3 className="text-sm font-semibold text-slate-200 tracking-wider uppercase">Recent Explorations</h3>
            </div>

            <div className="space-y-3">
                {history.length === 0 ? (
                    <div className="p-4 rounded-xl border border-dashed border-slate-800 bg-slate-900/30 text-center">
                        <p className="text-xs text-slate-500">No recent searches</p>
                    </div>
                ) : (
                    history.map((entry) => (
                        <div
                            key={entry.id}
                            className="group relative flex items-center gap-2"
                        >
                            <button
                                onClick={() => onSelect(entry)}
                                className="w-full flex flex-col gap-2 rounded-xl border border-white/5 bg-white/5 p-4 text-left transition hover:bg-white/10 hover:border-white/10"
                            >
                                <div className="flex items-start justify-between gap-2">
                                    <h4 className="font-medium text-slate-200 line-clamp-2 group-hover:text-white transition-colors pr-6">
                                        {entry.query}
                                    </h4>
                                    <ArrowRight className="w-4 h-4 text-slate-600 opacity-0 -translate-x-2 transition group-hover:opacity-100 group-hover:translate-x-0" />
                                </div>

                                <div className="flex items-center gap-2 text-xs text-slate-500">
                                    <Clock className="w-3 h-3" />
                                    <span>{new Date(entry.timestamp).toLocaleDateString()}</span>
                                    {entry.sources && (
                                        <span className="px-1.5 py-0.5 rounded-full bg-slate-800 text-slate-400">
                                            {Object.keys(entry.sources).length} sources
                                        </span>
                                    )}
                                </div>
                            </button>

                            <button
                                onClick={(e) => {
                                    e.stopPropagation()
                                    onDelete(entry.id)
                                }}
                                className="absolute top-2 right-2 opacity-0 group-hover:opacity-100 p-2 hover:bg-red-500/20 hover:text-red-400 text-slate-500 rounded-lg transition-all z-10"
                                title="Delete from history"
                            >
                                <Trash2 className="w-4 h-4" />
                            </button>
                        </div>
                    ))
                )}
            </div>
        </div>
    )
}
