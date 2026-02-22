import { useTranslations } from "next-intl"
import MapClient from "./MapClient";

export default function MapPage({ params: { locale } }: { params: { locale: string } }) {
    const t = useTranslations("common.navMenu")

    return (
        <div className="flex-1 w-full bg-background flex flex-col h-[calc(100vh-120px)]">
            <h1 className="text-3xl font-heading text-zinc-800 mb-6">{t("map")}</h1>
            <div className="flex-1 w-full h-full relative border-4 border-border shadow-shadow rounded-base overflow-hidden bg-white">
                <MapClient />
            </div>
        </div>
    )
}
