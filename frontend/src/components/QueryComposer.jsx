import { Send, Square, Upload, Loader2, FileText, Paperclip, Sparkles } from 'lucide-react'

export function QueryComposer({
    query,
    setQuery,
    handleSubmit,
    isLoading,
    isStopping,
    handleStop,
    handleFileUpload,
    uploadedFiles,
    devLaunch
}) {
    return (
        <section className="relative overflow-hidden rounded-3xl border border-white/30 bg-white/80 shadow-xl shadow-slate-200/60 backdrop-blur">
            <div className="absolute inset-0 pointer-events-none">
                <div className="absolute -top-28 left-16 h-64 w-64 rounded-full bg-sky-100 blur-3xl" />
                <div className="absolute -bottom-24 right-8 h-72 w-72 rounded-full bg-indigo-100 blur-3xl" />
            </div>

            <form onSubmit={handleSubmit} className="relative p-6 space-y-6">
                <div className="flex items-center gap-2 text-xs uppercase tracking-[0.3em] text-slate-400">
                    <Paperclip className="w-4 h-4" />
                    Research brief
                </div>

                <textarea
                    value={query}
                    onChange={(e) => setQuery(e.target.value)}
                    placeholder="What would you like DR Tulu to investigate today?"
                    disabled={isLoading}
                    rows={3}
                    className="w-full text-lg font-medium text-slate-800 placeholder:text-slate-400 bg-transparent border-none outline-none resize-none"
                    onKeyDown={(e) => {
                        if (e.key === 'Enter' && !e.shiftKey) {
                            e.preventDefault()
                            handleSubmit(e)
                        }
                    }}
                />

                <div className="flex flex-col gap-4">
                    <div className="flex flex-wrap items-center gap-3">
                        <label className={`inline-flex items-center gap-2 rounded-2xl border border-dashed border-slate-200 bg-white/70 px-4 py-2 text-sm font-medium text-slate-500 shadow-sm transition hover:border-slate-400 hover:text-slate-700 ${isLoading ? 'opacity-60 cursor-not-allowed' : 'cursor-pointer'}`}>
                            <Upload className="w-4 h-4" />
                            Attach files
                            <input
                                type="file"
                                accept=".pdf,.txt,.md"
                                multiple
                                onChange={handleFileUpload}
                                className="hidden"
                                disabled={isLoading}
                            />
                        </label>



                        {uploadedFiles.length > 0 && (
                            <div className="flex flex-wrap gap-2">
                                {uploadedFiles.map((file) => (
                                    <span key={file.name} className="inline-flex items-center gap-1 rounded-full bg-slate-900/5 px-3 py-1 text-xs font-semibold text-slate-600">
                                        <FileText className="w-3 h-3" />
                                        {file.name}
                                    </span>
                                ))}
                            </div>
                        )}
                    </div>

                    <div className="flex flex-wrap items-center justify-between gap-3">
                        <p className="text-sm text-slate-500">
                            DR Tulu automatically plans, searches, and synthesizes evidence before drafting the final report.
                        </p>

                        {isLoading ? (
                            <button
                                type="button"
                                onClick={handleStop}
                                disabled={isStopping}
                                className={`inline-flex items-center gap-2 rounded-2xl bg-gradient-to-r from-rose-500 to-orange-500 px-5 py-2 text-sm font-semibold text-white shadow-lg shadow-rose-500/30 ${isStopping ? 'cursor-wait opacity-80' : 'hover:shadow-rose-600/40'}`}
                            >
                                {isStopping ? (
                                    <>
                                        <Loader2 className="w-4 h-4 animate-spin" />
                                        Stopping
                                    </>
                                ) : (
                                    <>
                                        <Square className="w-4 h-4" />
                                        Stop Run
                                    </>
                                )}
                            </button>
                        ) : (
                            <button
                                type="submit"
                                onClick={handleSubmit}
                                disabled={!query.trim()}
                                className={`inline-flex items-center gap-2 rounded-2xl bg-slate-900 px-6 py-2 text-sm font-semibold text-white shadow-lg shadow-slate-900/20 transition ${!query.trim() ? 'opacity-40 cursor-not-allowed' : 'hover:-translate-y-0.5 hover:shadow-slate-900/40'}`}
                            >
                                <Send className="w-4 h-4" />
                                Launch Research
                            </button>
                        )}
                    </div>
                </div>
            </form>
        </section>
    )
}
