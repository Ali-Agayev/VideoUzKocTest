import React, { useState, useEffect } from 'react'
import { Clock, Download, Info, Play, AlertTriangle } from 'lucide-react'
import axios from 'axios'
import { useAuth } from '../context/AuthContext'

const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000'

export default function History() {
    const { user } = useAuth()
    const [generations, setGenerations] = useState([])
    const [isLoading, setIsLoading] = useState(true)

    useEffect(() => {
        const fetchHistory = async () => {
            if (!user) return
            try {
                const token = await user.getIdToken()
                const response = await axios.get(`${API_BASE}/history`, {
                    headers: { 'Authorization': `Bearer ${token}` }
                })
                setGenerations(response.data)
            } catch (error) {
                console.error('Fetch history failed:', error)
            } finally {
                setIsLoading(false)
            }
        }

        fetchHistory()
    }, [user])

    const formatDate = (dateStr) => {
        if (!dateStr) return ''
        const date = new Date(dateStr)
        return date.toLocaleDateString('az-AZ', { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' })
    }

    return (
        <div className="space-y-8 animate-in">
            <div className="flex items-center justify-between">
                <div>
                    <h2 className="text-2xl font-bold text-white">Generation History</h2>
                    <p className="text-slate-400 mt-1">Sizin əvvəlki yaradıcılıqlarınız</p>
                </div>
            </div>

            {isLoading ? (
                <div className="flex flex-col items-center justify-center p-20 glass rounded-3xl">
                    <div className="w-12 h-12 border-4 border-violet-500/20 border-t-violet-500 rounded-full animate-spin mb-4" />
                    <p className="text-slate-400 font-medium">Yüklənir...</p>
                </div>
            ) : generations.length === 0 ? (
                <div className="glass rounded-3xl p-16 text-center">
                    <div className="w-20 h-20 rounded-full bg-slate-800 flex items-center justify-center mx-auto mb-6">
                        <Clock size={32} className="text-slate-500" />
                    </div>
                    <h3 className="text-xl font-bold text-white mb-2">Hələ heç nə yoxdur</h3>
                    <p className="text-slate-400 max-w-md mx-auto">
                        Sizin yaratdığınız videolar burada görünəcək. İlk videonuzu yaratmağa başlayın!
                    </p>
                </div>
            ) : (
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                    {generations.map((gen) => (
                        <div key={gen.id} className="glass rounded-3xl p-6 space-y-4 hover:bg-white/10 transition-all cursor-pointer group relative overflow-hidden">
                            {/* Status logic */}
                            <div className="aspect-video bg-slate-900 rounded-2xl flex flex-col items-center justify-center border border-white/5 overflow-hidden relative">
                                {gen.status === 'completed' ? (
                                    <div className="w-full h-full flex items-center justify-center">
                                        <Play className="text-white/20 group-hover:text-violet-400 transition-colors" size={48} />
                                    </div>
                                ) : gen.status === 'failed' ? (
                                    <AlertTriangle className="text-rose-500/50" size={48} />
                                ) : (
                                    <div className="w-10 h-10 border-2 border-slate-700 border-t-violet-500 rounded-full animate-spin" />
                                )}
                            </div>

                            <div className="space-y-3">
                                <div className="flex items-center justify-between">
                                    <div className="text-[10px] font-bold text-slate-500 uppercase tracking-widest">{formatDate(gen.createdAt)}</div>
                                    <div className={`text-[10px] font-bold px-2 py-0.5 rounded-full uppercase tracking-tighter ${gen.status === 'completed' ? 'bg-emerald-500/10 text-emerald-400' :
                                            gen.status === 'failed' ? 'bg-rose-500/10 text-rose-400' :
                                                'bg-amber-500/10 text-amber-400'
                                        }`}>
                                        {gen.status}
                                    </div>
                                </div>

                                {gen.qualityTip && (
                                    <div className="bg-amber-500/5 border border-amber-500/10 rounded-xl p-3 flex gap-2">
                                        <Info size={14} className="text-amber-500 shrink-0 mt-0.5" />
                                        <p className="text-[10px] text-amber-200/60 leading-tight italic line-clamp-2">
                                            "{gen.qualityTip}"
                                        </p>
                                    </div>
                                )}

                                <div className="flex items-center justify-between pt-2">
                                    <div className="text-xs text-slate-500 font-mono truncate max-w-[120px]">
                                        #{gen.id.split('-')[0]}
                                    </div>
                                    {gen.status === 'completed' && (
                                        <a
                                            href={`${API_BASE}/result/${gen.id}`}
                                            download
                                            onClick={(e) => e.stopPropagation()}
                                            className="p-2 rounded-lg bg-violet-600/20 text-violet-400 hover:bg-violet-600/30 transition-all"
                                        >
                                            <Download size={16} />
                                        </a>
                                    )}
                                </div>
                            </div>
                        </div>
                    ))}
                </div>
            )}
        </div>
    )
}
