import React, { useState } from 'react'
import { Outlet, useNavigate, useLocation } from 'react-router-dom'
import { Video, LayoutDashboard, History, LogOut, Menu, X } from 'lucide-react'

export default function Layout() {
    const navigate = useNavigate()
    const location = useLocation()
    const [sidebarOpen, setSidebarOpen] = useState(false)

    const isActive = (path) => location.pathname === path

    const closeSidebar = () => setSidebarOpen(false)

    return (
        <div className="flex min-h-screen bg-slate-950 text-slate-100 overflow-hidden">
            {/* Mobile Menu Button */}
            <button
                onClick={() => setSidebarOpen(!sidebarOpen)}
                className="fixed top-4 left-4 z-50 lg:hidden w-12 h-12 rounded-xl bg-violet-600/20 border border-violet-500/30 flex items-center justify-center text-violet-400 hover:bg-violet-600/30 transition-all"
            >
                {sidebarOpen ? <X size={24} /> : <Menu size={24} />}
            </button>

            {/* Overlay for mobile */}
            {sidebarOpen && (
                <div
                    className="fixed inset-0 bg-black/50 z-30 lg:hidden"
                    onClick={closeSidebar}
                />
            )}

            {/* Sidebar */}
            <aside className={`
        fixed lg:static inset-y-0 left-0 z-40
        w-64 glass border-r border-white/5 flex flex-col
        transform transition-transform duration-300 ease-in-out
        ${sidebarOpen ? 'translate-x-0' : '-translate-x-full lg:translate-x-0'}
      `}>
                <div className="p-8">
                    <div className="flex items-center gap-3 text-violet-400 cursor-pointer" onClick={() => { navigate('/dashboard'); closeSidebar(); }}>
                        <div className="w-10 h-10 rounded-xl bg-violet-600/20 flex items-center justify-center border border-violet-500/30">
                            <Video size={24} />
                        </div>
                        <span className="font-bold text-xl tracking-tight text-white">VideoUzKoc</span>
                    </div>
                </div>

                <nav className="flex-1 px-4 space-y-2 mt-4">
                    <NavItem
                        icon={<LayoutDashboard size={20} />}
                        label="Dashboard"
                        active={isActive('/dashboard')}
                        onClick={() => { navigate('/dashboard'); closeSidebar(); }}
                    />
                    <NavItem
                        icon={<History size={20} />}
                        label="History"
                        active={isActive('/history')}
                        onClick={() => { navigate('/history'); closeSidebar(); }}
                    />
                </nav>

                <div className="p-4 mt-auto">
                    <div className="text-sm text-slate-500 font-medium text-center mb-4 uppercase tracking-widest bg-white/5 py-2 rounded-xl">Local Mode</div>
                </div>
            </aside>

            {/* Main Content */}
            <main className="flex-1 flex flex-col relative overflow-y-auto">
                {/* Header */}
                <header className="h-20 border-b border-white/5 px-8 lg:px-8 px-20 flex items-center justify-between sticky top-0 bg-slate-950/50 backdrop-blur-md z-10">
                    <div>
                        <h1 className="text-xl font-semibold text-white">
                            {location.pathname === '/dashboard' ? 'Create New Video' :
                                location.pathname === '/history' ? 'Generation History' : 'VideoUzKoc'}
                        </h1>
                    </div>
                    <div className="flex items-center gap-4">
                            <div className="w-10 h-10 rounded-full bg-gradient-to-tr from-violet-600 to-fuchsia-600 p-[2px]">
                                <div className="w-full h-full rounded-full bg-slate-900 border-2 border-slate-950 flex items-center justify-center">
                                    <span className="text-xs font-bold">LCL</span>
                                </div>
                            </div>
                    </div>
                </header>

                <div className="p-8 max-w-6xl mx-auto w-full">
                    <Outlet />
                </div>
            </main>
        </div>
    )
}

function NavItem({ icon, label, active, onClick }) {
    return (
        <button
            onClick={onClick}
            className={`w-full flex items-center gap-3 px-4 py-3 rounded-xl transition-all duration-300 ${active
                    ? 'bg-violet-600/20 text-violet-400 border border-violet-500/20'
                    : 'text-slate-400 hover:bg-white/5 hover:text-slate-200'
                }`}
        >
            {icon}
            <span className="font-medium text-sm">{label}</span>
            {active && <div className="ml-auto w-1.5 h-1.5 rounded-full bg-violet-400 shadow-[0_0_8px_rgba(167,139,250,0.8)]" />}
        </button>
    )
}
