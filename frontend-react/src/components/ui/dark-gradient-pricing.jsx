import { motion } from "framer-motion"
import { Check, X } from "lucide-react"
import { cn } from "@/lib/utils"
import { Button } from "@/components/ui/button"
import { Card } from "@/components/ui/card"

const Benefit = ({ text, checked }) => {
    return (
        <div className="flex items-center gap-3">
            {checked ? (
                <span className="grid size-4 place-content-center rounded-full bg-violet-600 text-sm text-white">
                    <Check className="size-3" />
                </span>
            ) : (
                <span className="grid size-4 place-content-center rounded-full bg-slate-700 text-sm text-slate-400">
                    <X className="size-3" />
                </span>
            )}
            <span className="text-sm text-slate-300">{text}</span>
        </div>
    )
}

export const PricingCard = ({
    tier,
    price,
    bestFor,
    CTA,
    benefits,
    className,
    onCTAClick,
}) => {
    return (
        <motion.div
            initial={{ filter: "blur(2px)" }}
            whileInView={{ filter: "blur(0px)" }}
            transition={{ duration: 0.5, ease: "easeInOut", delay: 0.25 }}
        >
            <Card
                className={cn(
                    "relative h-full w-full overflow-hidden border border-slate-700/50 bg-gradient-to-br from-slate-900/50 to-slate-800/80 p-6",
                    className,
                )}
            >
                <div className="flex flex-col items-center border-b border-slate-700/50 pb-6">
                    <span className="mb-6 inline-block text-slate-50">
                        {tier}
                    </span>
                    <span className="mb-3 inline-block text-4xl font-medium text-white">
                        {price}
                    </span>
                    <span className="bg-gradient-to-br from-slate-200 to-slate-500 bg-clip-text text-center text-transparent">
                        {bestFor}
                    </span>
                </div>
                <div className="space-y-4 py-9">
                    {benefits.map((benefit, index) => (
                        <Benefit key={index} {...benefit} />
                    ))}
                </div>
                <Button
                    className="w-full"
                    variant={tier === "Pro" ? "default" : "ghost"}
                    onClick={onCTAClick}
                >
                    {CTA}
                </Button>
            </Card>
        </motion.div>
    )
}
