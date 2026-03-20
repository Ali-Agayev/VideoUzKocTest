import React, { useState, useRef, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { Upload, Video, Image as ImageIcon, Sparkles, Mic2, PlayCircle, Info, Loader2, X } from 'lucide-react'
import axios from 'axios'
import { useAuth } from '../context/AuthContext'
import { useGeneration } from '../context/GenerationContext'

const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000'

export default function Dashboard() {
    const navigate = useNavigate()
    const { isGuest, user } = useAuth()
    const {
        srcFile, setSrcFile,
        drivingFile, setDrivingFile,
        voiceClone, setVoiceClone,
        srcTimestamp, setSrcTimestamp,
        clearFiles
    } = useGeneration()

    const [isUploading, setIsUploading] = useState(false)
    const srcVideoRef = useRef(null)
    const drivingVideoRef = useRef(null)
    const [activeJob, setActiveJob] = useState(null)

    // Check for existing jobs in localStorage
    useEffect(() => {
        const checkActiveJob = async () => {
            const savedJobId = localStorage.getItem('lastJobId')
            if (!savedJobId) return

            try {
                const response = await axios.get(`${API_BASE}/status/${savedJobId}`)
                const data = response.data
                if (data.status === 'processing' || data.status === 'pending' || data.status === 'started') {
                    setActiveJob({ id: savedJobId, ...data })
                } else if (data.status === 'completed' || data.status === 'failed') {
                    // Job is old/done, clear it if it's too old? For now just don't show as active
                    // localStorage.removeItem('lastJobId')
                }
            } catch (error) {
                console.error('Failed to fetch active job status:', error)
            }
        }

        checkActiveJob()
        const interval = setInterval(checkActiveJob, 5000)
        return () => clearInterval(interval)
    }, [])

    // Keep-alive: Ping backend every 10 minutes to prevent Render sleep
    useEffect(() => {
        const keepAlive = async () => {
            try {
                await axios.get(`${API_BASE}/health`, { timeout: 5000 })
                console.log('[Keep-Alive] Backend ping successful')
            } catch (error) {
                console.warn('[Keep-Alive] Backend ping failed:', error.message)
            }
        }

        // Initial ping
        keepAlive()

        // Set up interval (10 minutes = 600000ms)
        const interval = setInterval(keepAlive, 600000)

        // Cleanup on unmount
        return () => clearInterval(interval)
    }, [])

    const handleFileChange = (e, type) => {
        const file = e.target.files[0]
        if (!file) return

        if (type === 'src') setSrcFile(file)
        else setDrivingFile(file)
    }

    const handleGenerate = async () => {
        if (!srcFile || !drivingFile) return

        // Redirect guests to registration
        if (isGuest) {
            navigate('/register?redirect=generate')
            return
        }

        // Check if user has credits
        if (user && user.credits <= 0) {
            alert('Kreditiniz bitib! Davam etmək üçün paket alın.')
            navigate('/pricing')
            return
        }

        setIsUploading(true)

        try {
            // Get ID token
            const token = await user.getIdToken()
            const authHeaders = { 'Authorization': `Bearer ${token}` }

            // 1. Upload Source File
            const srcFormData = new FormData()
            srcFormData.append('file', srcFile) // Backend expects 'file'

            const uploadEndpoint = srcFile.type.startsWith('video') ? '/upload/video' : '/upload/image'
            const srcResponse = await axios.post(`${API_BASE}${uploadEndpoint}`, srcFormData, {
                headers: { ...authHeaders }
            })
            const imageId = srcResponse.data.image_id || srcResponse.data.video_id

            // 2. Upload Driving Video
            const drvFormData = new FormData()
            drvFormData.append('file', drivingFile)
            const drvResponse = await axios.post(`${API_BASE}/upload/video`, drvFormData, {
                headers: { ...authHeaders }
            })
            const videoId = drvResponse.data.video_id

            // 3. Call Generate
            const srcTimestampVal = srcVideoRef.current?.currentTime || 0
            const drvTimestampVal = drivingVideoRef.current?.currentTime || 0

            const generateFormData = new FormData()
            generateFormData.append('src_timestamp', srcTimestampVal)
            generateFormData.append('voice_clone', voiceClone)
            generateFormData.append('paste_back', false)

            // image_id and video_id must be query params based on backend signature
            const response = await axios.post(`${API_BASE}/generate`, generateFormData, {
                headers: { ...authHeaders },
                params: {
                    image_id: imageId,
                    video_id: videoId
                }
            })

            localStorage.setItem('lastJobId', response.data.job_id)
            navigate(`/processing/${response.data.job_id}`)
        } catch (error) {
            console.error('Generation failed:', error)
            let errorMsg = error.message
            if (error.response) {
                errorMsg += `\nStatus: ${error.response.status}`
                if (error.response.data?.detail) {
                    if (typeof error.response.data.detail === 'object') {
                        errorMsg += '\n' + JSON.stringify(error.response.data.detail, null, 2)
                    } else {
                        errorMsg += '\n' + error.response.data.detail
                    }
                }
            }
            alert('Error occurred:\n' + errorMsg + '\n\nCheck Console (F12) for details.')
        } finally {
            setIsUploading(false)
        }
    }

    const handleCancel = async (e) => {
        e.stopPropagation()
        if (!activeJob || !window.confirm('Bu prosesi dayandırmaq istədiyinizə əminsiniz?')) return

        try {
            await axios.post(`${API_BASE}/cancel/${activeJob.id}`)
            setActiveJob(null)
            localStorage.removeItem('lastJobId')
            clearFiles() // Clear selection slots when cancelled
        } catch (error) {
            console.error('Cancel failed:', error)
            alert('Ləğv etmək mümkün olmadı.')
        }
    }

    return (
        <div className="space-y-8 animate-in">
            {/* Active Job Overlay/Indicator */}
            {activeJob && (
                <div
                    onClick={() => navigate(`/processing/${activeJob.id}`)}
                    className="glass border-violet-500/30 bg-violet-600/5 p-6 rounded-[32px] flex items-center justify-between cursor-pointer hover:bg-violet-600/10 transition-all group"
                >
                    <div className="flex items-center gap-6">
                        <div className="w-14 h-14 rounded-2xl bg-violet-600/20 flex items-center justify-center text-violet-400 group-hover:scale-110 transition-transform">
                            <Loader2 className="animate-spin" size={28} />
                        </div>
                        <div className="space-y-1">
                            <h3 className="font-bold text-white flex items-center gap-2">
                                Gedişat: Hal-hazırda video hazırlanır...
                                <span className="text-[10px] bg-violet-500/20 text-violet-300 px-2 py-0.5 rounded-full border border-violet-500/30 uppercase tracking-widest">Aktiv</span>
                            </h3>
                            <p className="text-sm text-slate-400 font-inter">
                                Səhifədən çıxsanız belə proses davam edir. Bura vurun və gedişata baxın.
                            </p>
                        </div>
                    </div>
                    <div className="flex items-center gap-6">
                        <div className="text-right hidden sm:block">
                            <div className="text-3xl font-black text-violet-400 font-mono">
                                {activeJob.progress || 0}%
                            </div>
                            <div className="text-[10px] text-slate-500 font-bold uppercase tracking-widest mt-1">
                                Tamamlanma
                            </div>
                        </div>
                        <button
                            onClick={handleCancel}
                            className="bg-rose-500/10 hover:bg-rose-500/20 text-rose-400 p-3 rounded-2xl border border-rose-500/20 transition-all hover:scale-110 active:scale-95 z-20"
                            title="Dayandır"
                        >
                            <X size={20} />
                        </button>
                    </div>
                </div>
            )}

            <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
                {/* Source Section */}
                <div className="space-y-4">
                    <label className="flex items-center gap-2 text-sm font-semibold text-slate-400">
                        <Sparkles size={16} className="text-violet-400" />
                        1. Select Identity (Face Source)
                    </label>
                    <div className="glass rounded-3xl p-6 min-h-[400px] flex flex-col items-center justify-center border-dashed relative overflow-hidden group">
                        {srcFile ? (
                            <div className="w-full flex flex-col items-center">
                                {srcFile.type.startsWith('video') ? (
                                    <video
                                        ref={srcVideoRef}
                                        src={URL.createObjectURL(srcFile)}
                                        controls
                                        className="max-h-[300px] rounded-2xl shadow-2xl"
                                    />
                                ) : (
                                    <img
                                        src={URL.createObjectURL(srcFile)}
                                        className="max-h-[300px] rounded-2xl shadow-2xl object-cover"
                                        alt="Source"
                                    />
                                )}
                                <div className="mt-4 flex items-center justify-center">
                                    <button onClick={() => setSrcFile(null)} className="text-xs text-rose-400 hover:text-rose-300 font-semibold underline">Change</button>
                                </div>
                            </div>
                        ) : (
                            <label className="cursor-pointer flex flex-col items-center gap-4 w-full h-full justify-center group-hover:bg-white/5 transition-all">
                                <div className="w-16 h-16 rounded-2xl bg-violet-600/10 flex items-center justify-center text-violet-400 border border-violet-500/20 group-hover:scale-110 transition-transform">
                                    <ImageIcon size={32} />
                                </div>
                                <div className="text-center">
                                    <p className="font-bold text-slate-200">Upload Image or Video</p>
                                    <p className="text-sm text-slate-500">Maximum 50MB</p>
                                </div>
                                <input type="file" className="hidden" accept="image/*,video/*" onChange={(e) => handleFileChange(e, 'src')} />
                            </label>
                        )}
                    </div>
                </div>

                {/* Driving Section */}
                <div className="space-y-4">
                    <label className="flex items-center gap-2 text-sm font-semibold text-slate-400">
                        <PlayCircle size={16} className="text-fuchsia-400" />
                        2. Select Motion (Driving Video)
                    </label>
                    <div className="glass rounded-3xl p-6 min-h-[400px] flex flex-col items-center justify-center border-dashed relative overflow-hidden group">
                        {drivingFile ? (
                            <div className="w-full flex flex-col items-center">
                                <video
                                    ref={drivingVideoRef}
                                    src={URL.createObjectURL(drivingFile)}
                                    className="max-h-[300px] rounded-2xl shadow-2xl"
                                    alt="Driving"
                                    controls
                                />
                                <div className="mt-4 flex items-center justify-center w-full px-4">
                                    <button onClick={() => setDrivingFile(null)} className="text-xs text-rose-400 hover:text-rose-300 font-semibold underline font-inter">Change</button>
                                </div>
                            </div>
                        ) : (
                            <label className="cursor-pointer flex flex-col items-center gap-4 w-full h-full justify-center group-hover:bg-white/5 transition-all">
                                <div className="w-16 h-16 rounded-2xl bg-fuchsia-600/10 flex items-center justify-center text-fuchsia-400 border border-fuchsia-500/20 group-hover:scale-110 transition-transform">
                                    <Video size={32} />
                                </div>
                                <div className="text-center">
                                    <p className="font-bold text-slate-200">Upload Driving Video</p>
                                    <p className="text-sm text-slate-500">For motion mimicking</p>
                                </div>
                                <input type="file" className="hidden" accept="video/*" onChange={(e) => handleFileChange(e, 'driving')} />
                            </label>
                        )}
                    </div>
                </div>
            </div>

            {/* Options & Action */}
            <div className="glass rounded-3xl p-8 flex flex-col md:flex-row items-center justify-between gap-6 border-violet-500/10">
                <div className="flex items-center gap-6">
                    <div className="flex items-center gap-3">
                        <div className={`w-12 h-6 rounded-full p-1 cursor-pointer transition-all duration-300 ${voiceClone ? 'bg-violet-600' : 'bg-slate-700'}`}
                            onClick={() => setVoiceClone(!voiceClone)}>
                            <div className={`w-4 h-4 bg-white rounded-full shadow-md transform transition-transform duration-300 ${voiceClone ? 'translate-x-6' : 'translate-x-0'}`} />
                        </div>
                        <div className="flex flex-col">
                            <span className="text-sm font-bold flex items-center gap-1.5">
                                <Mic2 size={14} className="text-violet-400" />
                                Voice Cloning (OpenVoice V2)
                            </span>
                            <span className="text-[10px] text-slate-500">Adapt voice to source</span>
                        </div>
                    </div>
                </div>

                <button
                    onClick={handleGenerate}
                    disabled={!srcFile || !drivingFile || isUploading}
                    className="btn-primary flex items-center gap-3 min-w-[200px] justify-center"
                >
                    {isUploading ? (
                        <>
                            <Loader2 className="animate-spin" size={20} />
                            Processing...
                        </>
                    ) : (
                        <>
                            <Sparkles size={20} />
                            Start Creating
                        </>
                    )}
                </button>
            </div>
        </div>
    )
}
