"use client";

import { useTicketUpdates } from "@/hooks/useTicketUpdates";
import { useBatchStatus } from "@/hooks/useBatchStatus";
import { Badge } from "@/components/ui/badge";
import { useTranslations } from "next-intl";
import { Ban, Check, Mails } from "lucide-react";

export function ProcessingView({ batchId }: { batchId: string }) {
    const t = useTranslations("dashboard.processing");
    const { progress, tickets, isCompleted } = useTicketUpdates(batchId);
    const { data: batchStatus } = useBatchStatus(batchId);

    // Fallback logic: Use WebSocket progress if available, otherwise use HTTP polling state
    const hasWsData = progress.total > 0;
    const displayTotal = hasWsData ? progress.total : (batchStatus?.total || 0);
    const displayProcessed = Math.max(progress.processed, batchStatus?.processed || 0);
    const displayFailed = Math.max(progress.failed, batchStatus?.failed || 0);
    const displayPercentage = displayTotal > 0
        ? Math.round((displayProcessed / displayTotal) * 100)
        : (batchStatus?.progress || 0);

    const displayIsCompleted = isCompleted || batchStatus?.status?.toLowerCase() === "completed" || displayPercentage >= 100;

    return (
        <div className="w-full border-2 border-border shadow-shadow bg-background p-6 rounded-base flex flex-col gap-6">
            <div className="flex items-center justify-between">
                <h2 className="font-heading text-xl">{t("title")}</h2>
                {displayIsCompleted ? (
                    <Badge variant="default" className="bg-main text-white">{t("completed")}</Badge>
                ) : (
                    <Badge variant="neutral" className="bg-orange-100 text-orange-800 animate-pulse border-orange-300">
                        {t("processing")}
                    </Badge>
                )}
            </div>

            {/* Progress Bar Area */}
            <div className="flex flex-col gap-2">
                <div className="flex justify-between items-end text-sm font-medium">
                    <span className="text-zinc-600">
                        {t("analyzed", { processed: displayProcessed, total: displayTotal })}
                    </span>
                    <span className="font-heading text-xl text-main">{displayPercentage}%</span>
                </div>

                <div className="w-full h-6 bg-secondary border-2 border-border rounded-base overflow-hidden relative">
                    <div
                        className="h-full bg-main border-r-2 border-border transition-all duration-300"
                        style={{ width: `${displayPercentage}%` }}
                    />
                </div>

                <div className="flex gap-4 text-xs font-bold mt-1">
                    <span className="text-green-600"><Check />{t("success")}: {Math.max(0, displayProcessed - displayFailed)}</span>
                    <span className="text-red-500"><Ban />{t("failed")}: {displayFailed}</span>
                    <span className="text-zinc-500"><Mails />{t("queued")}: {Math.max(0, displayTotal - displayProcessed)}</span>
                </div>
            </div>

            {/* Real-time Ticker Area */}
            {tickets.length > 0 && (
                <div className="mt-4 flex flex-col gap-2">
                    <h3 className="font-heading text-lg mb-2 text-zinc-700">{t("recentTitle")}</h3>
                    <div className="max-h-64 overflow-y-auto border-2 border-border rounded-base bg-secondary-background">
                        <table className="w-full text-sm text-left">
                            <thead className="sticky top-0 bg-secondary border-b-2 border-border font-bold">
                                <tr>
                                    <th className="px-4 py-3">{t("table.id")}</th>
                                    <th className="px-4 py-3">{t("table.category")}</th>
                                    <th className="px-4 py-3">{t("table.manager")}</th>
                                    <th className="px-4 py-3">{t("table.office")}</th>
                                    <th className="px-4 py-3">{t("table.time")}</th>
                                </tr>
                            </thead>
                            <tbody>
                                {tickets.slice(0, 50).map((ticket, idx) => (
                                    <tr key={`${ticket.ticketId}-${idx}`} className="border-b-2 border-border last:border-0 bg-white hover:bg-zinc-50 transition-colors">
                                        <td className="px-4 py-3 font-mono text-xs">{ticket.ticketId.slice(0, 8)}</td>
                                        <td className="px-4 py-3 font-medium">
                                            {ticket.status === 'failed' ? (
                                                <span className="text-red-500">{t("table.failed")}</span>
                                            ) : (
                                                ticket.type
                                            )}
                                        </td>
                                        <td className="px-4 py-3 text-zinc-600">{ticket.managerName || '-'}</td>
                                        <td className="px-4 py-3 text-zinc-600">{ticket.office || '-'}</td>
                                        <td className="px-4 py-3 font-mono text-xs text-zinc-500">{ticket.processingTimeMs}ms</td>
                                    </tr>
                                ))}
                            </tbody>
                        </table>
                        {tickets.length === 0 && (
                            <div className="p-8 text-center text-zinc-500 font-medium italic">
                                {t("table.awaiting")}
                            </div>
                        )}
                    </div>
                </div>
            )}
        </div>
    );
}
