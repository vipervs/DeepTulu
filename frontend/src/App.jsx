import { useState, useEffect } from 'react'
import { Header } from './components/Header'
import { QueryComposer } from './components/QueryComposer'
import { InsightSidebar } from './components/InsightSidebar'
import { AgentWorkspace } from './components/AgentWorkspace'
import { RecentSearches } from './components/RecentSearches'
import { Sparkles } from 'lucide-react'

function App() {
    const [query, setQuery] = useState('')
    const [instructionType, setInstructionType] = useState('short_form')
    const [isLoading, setIsLoading] = useState(false)
    const [stage, setStage] = useState('')
    const [statusMessage, setStatusMessage] = useState('')
    const [toolCallCount, setToolCallCount] = useState(0)

    // Research state
    const [answer, setAnswer] = useState('')
    const [boxed, setBoxed] = useState('')
    const [sources, setSources] = useState({})
    const [uploadedFiles, setUploadedFiles] = useState([])

    // Live feed and timeline
    const [timeline, setTimeline] = useState([])
    const [insights, setInsights] = useState([])
    const [tokenStream, setTokenStream] = useState([])
    const [rubrics, setRubrics] = useState([])

    // History
    const [searchHistory, setSearchHistory] = useState(() => {
        try {
            const stored = localStorage.getItem('dr-tulu-history')
            return stored ? JSON.parse(stored) : []
        } catch {
            return []
        }
    })

    const handleLaunch = async () => {
        if (!query.trim()) return

        // Reset state
        setIsLoading(true)
        setStage('starting')
        setStatusMessage('Initializing research...')
        setAnswer('')
        setBoxed('')
        setSources({})
        setTimeline([])
        setInsights([])
        setTokenStream([])
        setRubrics([])
        setToolCallCount(0)

        try {
            const response = await fetch('http://localhost:8000/research', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    query,
                    instruction_type: instructionType,
                    files: uploadedFiles
                })
            })

            const reader = response.body.getReader()
            const decoder = new TextDecoder()

            while (true) {
                const { done, value } = await reader.read()
                if (done) break

                const chunk = decoder.decode(value)
                const lines = chunk.split('\n')

                for (const line of lines) {
                    if (!line.trim() || !line.startsWith('data: ')) continue

                    try {
                        const event = JSON.parse(line.slice(6))
                        handleEvent(event)
                    } catch (e) {
                        console.error('Failed to parse SSE:', e)
                    }
                }
            }
        } catch (error) {
            console.error('Research error:', error)
            setStatusMessage(`Error: ${error.message}`)
        } finally {
            setIsLoading(false)
        }
    }

    const handleEvent = (event) => {
        switch (event.type) {
            case 'stage':
                setStage(event.stage)
                setStatusMessage(event.message || '')
                break

            case 'status':
                setStatusMessage(event.message)
                break

            case 'token':
                setTokenStream(prev => [...prev.slice(-80), {
                    id: Date.now(),
                    content: event.content,
                    phase: event.phase
                }])
                break

            case 'tool_call':
                setToolCallCount(count => count + 1)
                setTimeline(prev => [...prev, {
                    id: Date.now(),
                    type: 'tool',
                    message: `Calling ${event.name}`,
                    detail: event.query
                }])
                setInsights(prev => [...prev, {
                    id: Date.now(),
                    type: 'tool',
                    message: `${event.name} requested`,
                    detail: event.query
                }])
                break

            case 'tool_result':
                // Don't add "returned data" events to Live Feed
                break

            case 'rubric':
                setRubrics(prev => {
                    const next = [...prev, {
                        id: `${event.name}-${Date.now()}`,
                        status: event.status,
                        name: event.name,
                        detail: event.detail
                    }]
                    return next.slice(-6)
                })

                // Filter out specific rubric events from Live Feed
                const excludedRubrics = ['Answer uses citations', 'Answer enclosed in <answer> tags']
                if (!excludedRubrics.includes(event.name)) {
                    setInsights(prev => [...prev, {
                        id: Date.now(),
                        type: 'rubric',
                        message: event.name,
                        detail: event.detail
                    }])
                }
                break

            case 'answer':
                setAnswer(event.content || '')
                setBoxed(event.boxed || '')
                if (event.content) {
                    saveToHistory(query, event.content, sources)
                }
                break

            case 'sources':
                setSources(prev => ({ ...prev, ...event.sources }))
                break

            default:
                break
        }
    }

    const saveToHistory = (queryText, answerContent, sourcesMap) => {
        const entry = {
            id: Date.now(),
            query: queryText,
            preview: answerContent?.replace(/<[^>]+>/g, '').slice(0, 160) || '',
            answer: { content: answerContent },
            sources: sourcesMap,
            timestamp: new Date().toISOString()
        }

        setSearchHistory(prev => {
            // Remove existing entry with same query to avoid duplicates
            const filtered = prev.filter(item => item.query !== queryText)
            const next = [entry, ...filtered].slice(0, 20)
            localStorage.setItem('dr-tulu-history', JSON.stringify(next))
            return next
        })
    }

    const handleStop = async () => {
        try {
            await fetch('http://localhost:8000/stop', { method: 'POST' })
            setIsLoading(false)
            setStatusMessage('Research stopped by user')
        } catch (error) {
            console.error('Stop error:', error)
        }
    }

    const handleFileUpload = (e) => {
        const files = Array.from(e.target.files)
        setUploadedFiles(files)
    }

    const handleHistorySelect = (entry) => {
        setQuery(entry.query)
        setAnswer(entry.answer.content)
        setSources(entry.sources || {})
        // Scroll to top
        window.scrollTo({ top: 0, behavior: 'smooth' })
    }

    const deleteFromHistory = (id) => {
        setSearchHistory(prev => {
            const next = prev.filter(item => item.id !== id)
            localStorage.setItem('dr-tulu-history', JSON.stringify(next))
            return next
        })
    }

    return (
        <div className="min-h-screen bg-gradient-to-br from-slate-950 via-slate-900 to-slate-950 text-slate-200 font-sans selection:bg-emerald-500/30">
            <div className="container mx-auto px-4 py-6 max-w-[1600px]">
                <Header
                    instructionType={instructionType}
                    setInstructionType={setInstructionType}
                    isLoading={isLoading}
                    stage={stage}
                    statusMessage={statusMessage}
                    toolCallCount={toolCallCount}
                />

                <main className="mt-8 grid grid-cols-12 gap-8">
                    {/* Left Sidebar: History */}
                    <div className="col-span-12 lg:col-span-2 hidden lg:block">
                        <RecentSearches
                            history={searchHistory}
                            onSelect={handleHistorySelect}
                            onDelete={deleteFromHistory}
                        />
                    </div>

                    {/* Main Content */}
                    <div className="col-span-12 lg:col-span-7 flex flex-col gap-8">
                        <QueryComposer
                            query={query}
                            setQuery={setQuery}
                            handleSubmit={(e) => {
                                e.preventDefault()
                                handleLaunch()
                            }}
                            handleStop={handleStop}
                            handleFileUpload={handleFileUpload}
                            isLoading={isLoading}
                            isStopping={false}
                            uploadedFiles={uploadedFiles}
                        />

                        {/* Agent Theater (Token Stream) */}
                        {(isLoading || tokenStream.length > 0) && (
                            <AgentWorkspace tokenStream={tokenStream} />
                        )}

                        {/* Answer Display */}
                        {answer && (
                            <div className="rounded-3xl border border-white/10 bg-white/5 backdrop-blur-xl shadow-2xl p-8 animate-in fade-in slide-in-from-bottom-4 duration-700">
                                <div className="flex items-center gap-3 mb-6 border-b border-white/10 pb-4">
                                    <div className="h-8 w-8 rounded-full bg-emerald-500/20 flex items-center justify-center">
                                        <Sparkles className="w-4 h-4 text-emerald-400" />
                                    </div>
                                    <h2 className="text-2xl font-semibold text-white">Research Report</h2>
                                </div>

                                <div
                                    className="prose prose-invert prose-lg max-w-none prose-headings:text-emerald-300 prose-a:text-emerald-400 hover:prose-a:text-emerald-300 prose-strong:text-white"
                                    dangerouslySetInnerHTML={{ __html: answer }}
                                />

                                {boxed && (
                                    <div className="mt-8 p-6 bg-emerald-950/30 border border-emerald-500/20 rounded-xl">
                                        <h4 className="text-sm font-semibold text-emerald-400 uppercase tracking-wider mb-2">Final Answer</h4>
                                        <div className="text-xl font-medium text-white font-mono">
                                            {boxed}
                                        </div>
                                    </div>
                                )}

                                {/* Sources Section */}
                                {Object.keys(sources).length > 0 && (
                                    <div className="mt-10 pt-6 border-t border-white/10">
                                        <h3 className="text-sm font-semibold text-slate-400 uppercase tracking-wider mb-4">Sources</h3>
                                        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                                            {Object.entries(sources).map(([id, source]) => (
                                                <a
                                                    key={id}
                                                    href={source.url}
                                                    target="_blank"
                                                    rel="noopener noreferrer"
                                                    className="flex items-start gap-3 p-3 rounded-lg bg-white/5 hover:bg-white/10 transition border border-white/5 hover:border-white/10 group"
                                                >
                                                    <div className="flex-shrink-0 w-6 h-6 rounded bg-slate-800 flex items-center justify-center text-xs font-mono text-slate-400 group-hover:text-white">
                                                        {id}
                                                    </div>
                                                    <div className="min-w-0">
                                                        <p className="text-sm font-medium text-slate-300 truncate group-hover:text-emerald-300 transition-colors">
                                                            {source.title || 'Untitled Source'}
                                                        </p>
                                                        <p className="text-xs text-slate-500 truncate">
                                                            {source.url}
                                                        </p>
                                                    </div>
                                                </a>
                                            ))}
                                        </div>
                                    </div>
                                )}
                            </div>
                        )}
                    </div>

                    {/* Right Sidebar: Live Feed */}
                    <div className="col-span-12 lg:col-span-3 hidden lg:block h-[calc(100vh-120px)] sticky top-6">
                        <InsightSidebar
                            insights={insights}
                            rubrics={rubrics}
                        />
                    </div>
                </main>
            </div>
        </div>
    )
}

export default App
