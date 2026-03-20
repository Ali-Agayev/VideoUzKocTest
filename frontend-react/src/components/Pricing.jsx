import { PricingCard } from "@/components/ui/dark-gradient-pricing"

export default function Pricing() {
    const handleCTAClick = (tier) => {
        console.log(`Selected plan: ${tier}`)
        // TODO: Integrate with Lemon Squeezy payment
    }

    return (
        <section className="relative overflow-hidden min-h-screen flex items-center justify-center p-4">
            <div className="relative z-10 mx-auto max-w-6xl w-full px-4 py-20 md:px-8">
                <div className="mb-12 space-y-3">
                    <h2 className="text-center text-3xl font-semibold leading-tight text-white sm:text-4xl sm:leading-tight md:text-5xl md:leading-tight">
                        Ehtiyacınıza Uyğun Paketi Seçin
                    </h2>
                    <p className="text-center text-base text-slate-400 md:text-lg">
                        İstədiyiniz paketi seçərək dərhal yaratmağa başlayın. Ödənişlər Lemon Squeezy vasitəsilə təhlükəsiz şəkildə həyata keçirilir.
                    </p>
                </div>

                <div className="grid grid-cols-1 gap-6 md:grid-cols-3">
                    <PricingCard
                        tier="Giriş"
                        price="$9.99"
                        bestFor="Yeni başlayanlar üçün ideal seçim"
                        CTA="Həftəlik Paket Al"
                        onCTAClick={() => handleCTAClick('Giriş')}
                        benefits={[
                            { text: "20 Video Yaradılması", checked: true },
                            { text: "Standart Keyfiyyət (512px)", checked: true },
                            { text: "Audio Merging", checked: true },
                            { text: "24 Saatlıq Bulud Saxlanc", checked: true },
                            { text: "Səs Klonlama", checked: false },
                            { text: "Prioritet Növbə", checked: false },
                        ]}
                    />

                    <PricingCard
                        tier="Pro"
                        price="$24.99"
                        bestFor="Daha çox imkan və sürət həvəskarları üçün"
                        CTA="Pro-ya Keçid Et"
                        onCTAClick={() => handleCTAClick('Pro')}
                        benefits={[
                            { text: "60 Video Yaradılması", checked: true },
                            { text: "Səs Klonlama (OpenVoice V2)", checked: true },
                            { text: "Prioritet Növbə", checked: true },
                            { text: "Yüksək Keyfiyyət (1024px)", checked: true },
                            { text: "Video Tarixçəsi", checked: true },
                            { text: "Limitsiz Səs Klonlama", checked: false },
                        ]}
                        className="border-violet-500/50"
                    />

                    <PricingCard
                        tier="Ultra"
                        price="$59.99"
                        bestFor="Professional istifadəçilər və agentliklər üçün"
                        CTA="Ultra Paket Al"
                        onCTAClick={() => handleCTAClick('Ultra')}
                        benefits={[
                            { text: "200 Video Yaradılması", checked: true },
                            { text: "Bütün Pro İmkanlar", checked: true },
                            { text: "Limitsiz Səs Klonlama", checked: true },
                            { text: "Reklamsız Yükləmə", checked: true },
                            { text: "Prioritet Texniki Dəstək", checked: true },
                            { text: "API Access", checked: true },
                        ]}
                    />
                </div>

                {/* Enterprise Section */}
                <div className="mt-20 glass rounded-[2rem] p-8 flex flex-col md:flex-row items-center gap-8 border-violet-500/10">
                    <div className="w-16 h-16 rounded-2xl bg-violet-600/10 flex items-center justify-center text-violet-400">
                        <svg className="w-8 h-8" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 3v4M3 5h4M6 17v4m-2-2h4m5-16l2.286 6.857L21 12l-5.714 2.143L13 21l-2.286-6.857L5 12l5.714-2.143L13 3z" />
                        </svg>
                    </div>
                    <div className="flex-1 text-center md:text-left">
                        <h4 className="text-xl font-bold text-white mb-2">Xüsusi Korporativ Həllər</h4>
                        <p className="text-slate-400 text-sm">
                            Ayda 1000-dən çox video yaratmaq istəyən komandalar üçün xüsusi endirimlər mövcuddur.
                        </p>
                    </div>
                    <button
                        onClick={() => handleCTAClick('Enterprise')}
                        className="px-8 py-3 rounded-xl border border-violet-500/30 text-violet-400 font-bold hover:bg-violet-600/10 transition-all whitespace-nowrap"
                    >
                        Bizimlə Əlaqə
                    </button>
                </div>
            </div>
        </section>
    )
}
