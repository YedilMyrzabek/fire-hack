"use client";

import { useProcessedTicketsData } from "@/hooks/useTicketsData";
import { AssistantChat } from "@/components/chat/AssistantChat";
import { Button } from "@/components/ui/button";
import Link from "next/link";
import { useTranslations } from "next-intl";

export default function AIAssistantClient() {
    const { data } = useProcessedTicketsData();
    const t = useTranslations("assistant.assistant");

    if (!data) {
        return (
            <div className="w-full h-full flex flex-col items-center justify-center gap-4 mt-20">
                <h2 className="font-heading text-xl text-zinc-500">{t("noData")}</h2>
                <p className="text-zinc-500 text-sm">{t("noDataDesc")}</p>
                <Button asChild>
                    <Link href="/dashboard">{t("goDashboard")}</Link>
                </Button>
            </div>
        );
    }

    // When data is available, show the chat taking up the full screen height
    return (
        <div className="w-full h-[calc(100vh-140px)] flex flex-col gap-4">
            <div className="flex flex-col gap-2">
                <h1 className="font-heading text-2xl">{t("title")}</h1>
                <p className="text-sm text-zinc-500" dangerouslySetInnerHTML={{ __html: t.raw("context").replace("{count}", String(data.totalTickets)) }} />
            </div>
            <div className="flex-1 w-full max-w-4xl self-center border-2 border-border shadow-shadow rounded-base overflow-hidden">
                <AssistantChat />
            </div>
        </div>
    );
}
