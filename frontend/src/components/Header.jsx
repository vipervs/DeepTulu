import { Sparkles, Activity } from 'lucide-react'

const RESPONSE_OPTIONS = [
    { value: 'exact_answer', label: 'Exact' },
    { value: 'short_form', label: 'Brief' },
    { value: 'long_form', label: 'Report' }
]

const STAGE_COPY = {
    plan: { label: 'Planning', accent: 'from-sky-400 to-blue-500' },
    reasoning: { label: 'Reasoning', accent: 'from-indigo-400 to-purple-500' },
    search: { label: 'Researching', accent: 'from-amber-400 to-orange-500' },
    synthesis: { label: 'Synthesizing', accent: 'from-emerald-400 to-green-500' },
    complete: { label: 'Complete', accent: 'from-emerald-500 to-lime-500' }
}

export function Header({
    instructionType,
    setInstructionType,
    isLoading,
    stage,
    statusMessage,
    toolCallCount
}) {
    const activeStage = STAGE_COPY[stage] || { label: 'Idle', accent: 'from-slate-400 to-slate-600' }

    return (
        <header className="mb-8">
            <div className="flex flex-col gap-6 lg:flex-row lg:items-center lg:justify-between">
                <div className="flex items-center gap-4">
                    <div className="p-3 rounded-2xl bg-gradient-to-br from-slate-900 to-slate-700 text-white shadow-lg">
                        <Sparkles className="w-6 h-6" />
                    </div>
                    <div>
                        <p className="text-xs uppercase tracking-[0.3em] text-slate-400">Deep Research Stack</p>
                        <h1 className="text-2xl font-semibold text-slate-900">DR Tulu Observatory</h1>
                    </div>
                </div>

                <div className="flex flex-col gap-3 lg:items-end">
                    <div className="flex items-center gap-3">
                        <div className={`flex items-center gap-2 px-3 py-2 rounded-2xl text-sm font-semibold text-white bg-gradient-to-r ${activeStage.accent}`}>
                            <Activity className="w-4 h-4" />
                            <span>{activeStage.label}</span>
                        </div>
                        <span className="text-xs uppercase tracking-[0.3em] text-slate-400">{toolCallCount} tool calls</span>
                    </div>
                    <p className="text-sm text-slate-500 max-w-[360px] text-right">{statusMessage || 'Idle and ready for the next research brief.'}</p>
                </div>
            </div>

            <div className="mt-6 flex flex-wrap items-center gap-2">
                {RESPONSE_OPTIONS.map((option) => {
                    const isActive = instructionType === option.value
                    return (
                        <button
                            key={option.value}
                            disabled={isLoading}
                            onClick={() => setInstructionType(option.value)}
                            className={`px-4 py-2 rounded-full text-sm font-medium transition-all border ${isActive
                                ? 'bg-slate-900 text-white border-slate-900 shadow-lg shadow-slate-900/20'
                                : 'text-slate-500 border-slate-200 hover:border-slate-400'} ${isLoading ? 'opacity-60 cursor-not-allowed' : ''}`}
                        >
                            {option.label}
                        </button>
                    )
                })}
            </div>
        </header>
    )
}
