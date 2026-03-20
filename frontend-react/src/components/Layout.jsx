import React, { useState } from 'react'
import { Outlet, useNavigate, useLocation } from 'react-router-dom'
import { Video, LayoutDashboard, History, CreditCard, LogOut, Menu, X } from 'lucide-react'
import { useAuth } from '../context/AuthContext'

export default function Layout() {
    const navigate = useNavigate()
    const location = useLocation()
    const { isGuest, credits, logout } = useAuth()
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
                    <NavItem
                        icon={<CreditCard size={20} />}
                        label="Pricing"
                        active={isActive('/pricing')}
                        onClick={() => { navigate('/pricing'); closeSidebar(); }}
                    />
                </nav>

                <div className="p-4 mt-auto">
                    <div className="glass rounded-2xl p-4 border-violet-500/20 bg-violet-500/5">
                        <div className="text-sm text-slate-400 mb-2">Your Balance</div>
                        <div className="text-lg font-bold text-white flex items-center gap-2">
                            {credits} {credits === 1 ? 'Credit' : 'Credits'}
                        </div>
                        {isGuest ? (
                            <button
                                onClick={() => { navigate('/register'); closeSidebar(); }}
                                className="mt-3 w-full py-2 rounded-lg bg-violet-600 text-white text-xs font-semibold hover:bg-violet-500 transition-all"
                            >
                                Sign Up for Credits
                            </button>
                        ) : (
                            <button
                                onClick={() => { navigate('/pricing'); closeSidebar(); }}
                                className="mt-3 w-full py-2 rounded-lg bg-violet-600/20 text-violet-300 text-xs font-semibold hover:bg-violet-600/30 transition-all"
                            >
                                Add Credits
                            </button>
                        )}
                    </div>

                    {!isGuest && (
                        <button
                            onClick={() => { logout(); navigate('/login'); closeSidebar(); }}
                            className="mt-4 w-full flex items-center justify-center gap-2 py-2 rounded-lg text-slate-400 hover:text-white hover:bg-white/5 transition-all text-sm"
                        >
                            <LogOut size={16} />
                            Sign Out
                        </button>
                    )}
                </div>
            </aside>

            {/* Main Content */}
            <main className="flex-1 flex flex-col relative overflow-y-auto">
                {/* Header */}
                <header className="h-20 border-b border-white/5 px-8 lg:px-8 px-20 flex items-center justify-between sticky top-0 bg-slate-950/50 backdrop-blur-md z-10">
                    <div>
                        <h1 className="text-xl font-semibold text-white">
                            {location.pathname === '/dashboard' ? 'Create New Video' :
                                location.pathname === '/pricing' ? 'Pricing Plans' :
                                    location.pathname === '/history' ? 'Generation History' : 'VideoUzKoc'}
                        </h1>
                    </div>
                    <div className="flex items-center gap-4">
                        {isGuest ? (
                            <button
                                onClick={() => navigate('/login')}
                                className="px-4 py-2 rounded-lg bg-violet-600 text-white text-sm font-semibold hover:bg-violet-500 transition-all"
                            >
                                Sign In
                            </button>
                        ) : (
                            <div className="w-10 h-10 rounded-full bg-gradient-to-tr from-violet-600 to-fuchsia-600 p-[2px]">
                                <div className="w-full h-full rounded-full bg-slate-900 border-2 border-slate-950 flex items-center justify-center">
                                    <span className="text-xs font-bold">JD</span>
                                </div>
                            </div>
                        )}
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
