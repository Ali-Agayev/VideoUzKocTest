import React, { useState, useEffect } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { Loader2, CheckCircle2, AlertCircle, Download, ArrowLeft, ExternalLink, Sparkles, Cpu, Mic2, Info } from 'lucide-react'
import axios from 'axios'
import { motion, AnimatePresence } from 'framer-motion'
import { useGeneration } from '../context/GenerationContext'

const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000'

export default function ProcessingRoom() {
    const { jobId } = useParams()
    const navigate = useNavigate()
    const { clearFiles } = useGeneration()
    const [status, setStatus] = useState('pending')
    const [error, setError] = useState(null)
    const [progress, setProgress] = useState(0)
    const [qualityTip, setQualityTip] = useState(null)

    const handleCancel = async () => {
        if (!window.confirm('Bu prosesi dayandırmaq istədiyinizə əminsiniz?')) return
        try {
            await axios.post(`${API_BASE}/cancel/${jobId}`)
            localStorage.removeItem('lastJobId')
            await clearFiles()
            navigate('/dashboard')
        } catch (err) {
            console.error('Cancel failed:', err)
            alert('Ləğv etmək mümkün olmadı.')
        }
    }

    useEffect(() => {
        let interval = setInterval(async () => {
            try {
                const response = await axios.get(`${API_BASE}/status/${jobId}`)
                const data = response.data
                setStatus(data.status)
                if (data.error) setError(data.error)
                if (data.quality_tip) setQualityTip(data.quality_tip)

                // Progress simulation or extraction if backend supports it
                if (data.status === 'processing') {
                    // If backend provides progress, use it
                    if (data.progress) {
                        // Parse progress if it's a string like "50%"
                        const progVal = parseInt(data.progress)
                        if (!isNaN(progVal)) setProgress(progVal)
                    } else {
                        setProgress(prev => Math.min(prev + 1, 95))
                    }
                } else if (data.status === 'completed' || data.status === 'failed') {
                    if (data.status === 'completed') setProgress(100)
                    localStorage.removeItem('lastJobId')
                    clearFiles() // Clears from DB and context
                    clearInterval(interval)
                }
            } catch (err) {
                console.error('Polling error:', err)
            }
        }, 2000)

        return () => clearInterval(interval)
    }, [jobId])

    return (
        <div className="max-w-4xl mx-auto space-y-12 py-12 animate-in">
            <div className="flex items-center justify-between">
                <button onClick={() => navigate('/dashboard')} className="flex items-center gap-2 text-slate-400 hover:text-white transition-colors group">
                    <ArrowLeft size={20} className="group-hover:-translate-x-1 transition-transform" />
                    <span>Back to Dashboard</span>
                </button>
                <div className="flex items-center gap-4 text-xs font-mono text-slate-500 bg-white/5 px-4 py-2 rounded-full border border-white/5">
                    ID: {jobId}
                </div>
            </div>

            <div className="glass rounded-[40px] p-12 flex flex-col items-center text-center space-y-8 relative overflow-hidden">
                {/* Animated background pulse */}
                <div className="absolute inset-0 bg-gradient-to-tr from-violet-600/5 to-fuchsia-600/5 animate-pulse" />

                <AnimatePresence mode="wait">
                    {status === 'completed' ? (
                        <motion.div
                            key="completed"
                            initial={{ scale: 0.8, opacity: 0 }}
                            animate={{ scale: 1, opacity: 1 }}
                            className="space-y-8 w-full relative z-10"
                        >
                            <div className="w-24 h-24 rounded-full bg-emerald-500/20 flex items-center justify-center mx-auto border border-emerald-500/30">
                                <CheckCircle2 size={48} className="text-emerald-400" />
                            </div>
                            <div>
                                <h2 className="text-3xl font-bold text-white mb-2">Video Ready!</h2>
                                <p className="text-slate-400">AI processing completed successfully.</p>
                            </div>

                            <div className="relative group max-w-lg mx-auto">
                                <video
                                    src={`${API_BASE}/result/${jobId}`}
                                    controls
                                    className="w-full rounded-2xl shadow-2xl border border-white/10"
                                />
                            </div>

                            <div className="flex flex-col sm:flex-row items-center justify-center gap-4">
                                <a
                                    href={`${API_BASE}/result/${jobId}`}
                                    download
                                    className="btn-primary w-full sm:w-auto flex items-center gap-2"
                                >
                                    <Download size={20} />
                                    Download (.mp4)
                                </a>
                                <button
                                    onClick={() => navigate('/dashboard')}
                                    className="w-full sm:w-auto px-6 py-3 rounded-xl border border-white/10 hover:bg-white/5 text-slate-300 transition-all font-medium"
                                >
                                    Create New
                                </button>
                            </div>
                        </motion.div>
                    ) : status === 'failed' ? (
                        <motion.div key="failed" className="space-y-6 relative z-10 w-full">
                            <div className="w-20 h-20 rounded-full bg-rose-500/20 flex items-center justify-center mx-auto border border-rose-500/30 text-rose-400">
                                <AlertCircle size={40} />
                            </div>
                            <h2 className="text-2xl font-bold text-white">Error Occurred</h2>
                            <div className="bg-rose-500/10 border border-rose-500/20 rounded-xl p-4 max-w-lg mx-auto overflow-auto max-h-[200px]">
                                <code className="text-rose-300 text-xs font-mono break-all whitespace-pre-wrap">
                                    {error || 'Server encountered an unexpected error during processing.'}
                                </code>
                            </div>
                            <button onClick={() => navigate('/dashboard')} className="btn-primary">Back to Dashboard</button>
                        </motion.div>
                    ) : (
                        <motion.div key="processing" className="space-y-12 w-full relative z-10">
                            <div className="relative">
                                <div className="w-32 h-32 rounded-[2rem] bg-gradient-to-tr from-violet-600 to-fuchsia-600 flex items-center justify-center mx-auto shadow-[0_0_50px_rgba(139,92,246,0.3)] animate-bounce">
                                    <Cpu size={56} className="text-white" />
                                </div>
                                <div className="absolute top-0 right-1/3 w-8 h-8 rounded-full bg-fuchsia-400 blur-2xl animate-pulse" />
                            </div>

                            <div className="space-y-4">
                                <div className="flex items-center justify-center gap-3 text-2xl font-bold text-white">
                                    <Loader2 className="animate-spin text-violet-400" size={28} />
                                    {status === 'processing' ? 'AI Processing Video...' : 'Waiting in Queue...'}
                                </div>
                                <p className="text-slate-400 max-w-sm mx-auto">
                                    GPU power is being utilized. Please don't close the window.
                                </p>
                                <button
                                    onClick={handleCancel}
                                    className="text-xs text-rose-400/60 hover:text-rose-400 font-semibold border border-rose-400/20 px-4 py-1.5 rounded-full hover:bg-rose-400/10 transition-all mt-2"
                                >
                                    Prosesi dayandır
                                </button>
                            </div>

                            <div className="max-w-md mx-auto w-full space-y-3">
                                <div className="flex justify-between text-xs font-bold text-slate-500 tracking-wider">
                                    <span>PROGRESS</span>
                                    <span>{progress}%</span>
                                </div>
                                <div className="h-4 w-full bg-slate-900 rounded-full overflow-hidden p-1 border border-white/5">
                                    <motion.div
                                        className="h-full bg-gradient-to-r from-violet-600 via-fuchsia-500 to-violet-600 bg-[length:200%_auto] animate-gradient-pulse rounded-full"
                                        initial={{ width: 0 }}
                                        animate={{ width: `${progress}%` }}
                                        transition={{ type: 'spring', damping: 20 }}
                                    />
                                </div>
                                <div className="grid grid-cols-3 gap-2 mt-4">
                                    <StatusStep active={status === 'processing'} completed={status === 'completed'} label="Preparation" />
                                    <StatusStep active={status === 'processing'} label="AI Synthesis" />
                                    <StatusStep active={false} label="Finalization" />
                                </div>
                            </div>

                            {/* QUALITY TIP (Expert Pilot Advice) */}
                            {qualityTip && (
                                <motion.div
                                    initial={{ opacity: 0, y: 10 }}
                                    animate={{ opacity: 1, y: 0 }}
                                    className="max-w-md mx-auto p-5 rounded-2xl bg-amber-500/10 border border-amber-500/20 text-left flex gap-4"
                                >
                                    <div className="w-10 h-10 rounded-full bg-amber-500/20 flex items-center justify-center shrink-0">
                                        <Info size={20} className="text-amber-400" />
                                    </div>
                                    <div className="space-y-1">
                                        <h4 className="text-xs font-bold text-amber-400 uppercase tracking-widest">AI Keyfiyyət Məsləhəti</h4>
                                        <p className="text-sm text-amber-200/80 leading-relaxed font-inter italic">
                                            "{qualityTip}"
                                        </p>
                                    </div>
                                </motion.div>
                            )}
                        </motion.div>
                    )}
                </AnimatePresence>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                <InfoCard icon={<Sparkles className="text-amber-400" />} title="High Quality" text="Rendered at 1024px resolution for you." />
                <InfoCard icon={<Mic2 className="text-violet-400" />} title="Voice Synthesis" text="Voice tone fully adapted with OpenVoice V2." />
                <InfoCard icon={<ExternalLink className="text-blue-400" />} title="Cloud Storage" text="Result will be stored on server for 24 hours." />
            </div>
        </div>
    )
}

function StatusStep({ active, completed, label }) {
    return (
        <div className={`flex flex-col items-center gap-2 p-3 rounded-2xl border transition-all ${active ? 'bg-violet-600/10 border-violet-500/30' : 'border-transparent opacity-40'}`}>
            <div className={`w-2 h-2 rounded-full ${active ? 'bg-violet-400 animate-pulse' : 'bg-slate-500'}`} />
            <span className="text-[10px] font-bold uppercase tracking-widest">{label}</span>
        </div>
    )
}

function InfoCard({ icon, title, text }) {
    return (
        <div className="glass p-6 rounded-3xl space-y-2 border-white/5">
            <div className="w-10 h-10 rounded-xl bg-white/5 flex items-center justify-center mb-4">
                {icon}
            </div>
            <h4 className="font-bold text-white text-sm">{title}</h4>
            <p className="text-xs text-slate-500 leading-relaxed">{text}</p>
        </div>
    )
}
