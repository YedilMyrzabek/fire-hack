"use client"

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { useTranslations } from "next-intl";
import { useState, useEffect } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { useUploadTickets, useProcessedTicketsData } from "@/hooks/useTicketsData";
import { useAnalyticsSummary, useAnalyticsDistribution } from "@/hooks/useAnalytics";
import {
    AnalyticsTypeDistribution,
    AnalyticsSentimentDistribution,
    AnalyticsLanguageDistribution,
    AnalyticsSegmentDistribution,
    AnalyticsOfficeDistribution
} from "@/types/api";
import { useBatchStatus } from "@/hooks/useBatchStatus";
import { useTicketUpdates } from "@/hooks/useTicketUpdates";
import { ProcessingView } from "@/components/dashboard/ProcessingView";
import { PieChart, Pie, Cell, BarChart, Bar, XAxis, YAxis, CartesianGrid } from 'recharts';
import { ChartContainer, ChartTooltip, ChartTooltipContent } from "@/components/ui/chart";

export default function DashboardClient() {
    const t = useTranslations("dashboard.dashboard");
    const queryClient = useQueryClient();
    const [files, setFiles] = useState<File[]>([]);
    const mutation = useUploadTickets();
    const { data: processedData } = useProcessedTicketsData();

    // Track the status of the current processing batch (deduplicated by React Query with ProcessingView)
    const { data: batchStatus } = useBatchStatus(processedData?.batchId);
    const { isCompleted: wsIsCompleted } = useTicketUpdates(processedData?.batchId || "");
    const isBatchComplete = wsIsCompleted || batchStatus?.status?.toLowerCase() === "completed";

    // Only start fetching global analytics ONCE an upload has returned standard Processed Tickets Data AND processing is complete
    const shouldFetchAnalytics = !!processedData && isBatchComplete;

    const { data: analytics, isLoading: analyticsLoading } = useAnalyticsSummary(shouldFetchAnalytics);
    const { data: distribution, isLoading: distributionLoading } = useAnalyticsDistribution(['office', 'type'], shouldFetchAnalytics);

    useEffect(() => {
        // Formally invalidate caches on completion so fresh data is guaranteed
        if (isBatchComplete) {
            queryClient.invalidateQueries({ queryKey: ["analyticsSummary"] });
            queryClient.invalidateQueries({ queryKey: ["analyticsDistribution"] });
        }
    }, [isBatchComplete, queryClient]);

    const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
        if (e.target.files && e.target.files.length > 0) {
            setFiles(Array.from(e.target.files));
        } else {
            setFiles([]);
        }
    };

    const handleUpload = () => {
        if (files.length > 0) {
            mutation.mutate(files);
        }
    };

    return (
        <div className="w-full flex flex-col gap-8">
            {/* Upload Section */}
            <div className="w-full h-48 border-2 border-border shadow-shadow bg-background flex flex-col items-center justify-center p-6 rounded-base">
                <h2 className="font-heading text-xl mb-2">{t("uploadTitle")}</h2>
                <p className="text-sm text-zinc-500 mb-6 font-medium">{t("uploadDesc")}</p>
                <div className="flex gap-4 w-full max-w-lg">
                    <Input
                        className="flex-1 cursor-pointer"
                        id="csv"
                        type="file"
                        accept=".csv, image/png, image/jpeg, image/jpg"
                        multiple
                        onChange={handleFileChange}
                        disabled={mutation.isPending}
                    />
                    <Button
                        className="cursor-pointer min-w-[140px]"
                        onClick={handleUpload}
                        disabled={files.length === 0 || mutation.isPending}
                    >
                        {mutation.isPending
                            ? t("uploading")
                            : files.length > 0 ? t("uploadMultiple", { count: files.length }) : t("upload")
                        }
                    </Button>
                </div>
            </div>

            {/* Live Upload & Processing Status */}
            {processedData && processedData.batchId && (
                <ProcessingView batchId={processedData.batchId} />
            )}

            {/* Global Analytics Summary */}
            <div className="w-full flex flex-col gap-8">
                <h2 className="font-heading text-3xl">{t("globalAnalytics")}</h2>

                {!processedData || !isBatchComplete ? (
                    <div className="w-full p-8 border-2 border-border shadow-shadow bg-secondary-background flex flex-col items-center justify-center rounded-base text-center">
                        <span className="font-heading text-xl text-zinc-700 mb-2">{t("awaitingData")}</span>
                        <p className="text-zinc-500 font-medium">{t("awaitingDataDesc")}</p>
                    </div>
                ) : analyticsLoading ? (
                    <div className="w-full h-48 border-2 border-border shadow-shadow bg-secondary-background flex items-center justify-center rounded-base">
                        <span className="animate-pulse font-heading text-lg text-zinc-500">{t("loading")}</span>
                    </div>
                ) : analytics ? (
                    <>
                        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
                            <div className="p-5 border-2 border-border rounded-base bg-white">
                                <span className="block text-sm text-zinc-500 font-medium">{t("stats.total")}</span>
                                <span className="font-heading text-4xl">{analytics.overview.totalTickets}</span>
                            </div>
                            <div className="p-5 border-2 border-border rounded-base bg-white">
                                <span className="block text-sm text-zinc-500 font-medium">{t("stats.processed")}</span>
                                <span className="font-heading text-4xl text-green-600">{analytics.overview.processedTickets}</span>
                                <span className="text-xs text-zinc-400 ml-2">({((analytics.overview.processedTickets / analytics.overview.totalTickets) * 100).toFixed(1)}%)</span>
                            </div>
                            <div className="p-5 border-2 border-border rounded-base bg-white">
                                <span className="block text-sm text-zinc-500 font-medium">{t("stats.failed")}</span>
                                <span className="font-heading text-4xl text-red-500">{analytics.overview.failedTickets}</span>
                            </div>
                            <div className="p-5 border-2 border-border rounded-base bg-white">
                                <span className="block text-sm text-zinc-500 font-medium">{t("stats.avgTime")}</span>
                                <span className="font-heading text-4xl">{analytics.overview.avgProcessingTimeMs} <span className="text-sm">ms</span></span>
                            </div>
                        </div>

                        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-6 auto-rows-[minmax(300px,max-content)]">
                            {/* Type Distribution (Pie Chart) - Wide */}
                            <div className="p-6 border-2 border-border rounded-base bg-white shadow-shadow h-full xl:col-span-2 xl:row-span-1">
                                <h3 className="font-heading text-xl mb-4 border-b-2 border-border pb-2">{t("charts.category")} (Жалобы и т.д.)</h3>
                                <div className="h-[300px] w-full mt-auto">
                                    <ChartContainer config={{ count: { label: "Количество" } }} className="h-full w-full">
                                        <PieChart>
                                            <Pie
                                                data={analytics.byType}
                                                dataKey="count"
                                                nameKey="name"
                                                cx="50%"
                                                cy="50%"
                                                outerRadius={100}
                                                label={({ payload, percent }) => `${payload?.name} ${((percent || 0) * 100).toFixed(0)}%`}
                                            >
                                                {analytics.byType.map((entry: AnalyticsTypeDistribution, index: number) => (
                                                    <Cell key={`cell-${index}`} fill={['#BEF264', '#FCD34D', '#FCA5A5', '#93C5FD', '#D8B4FE'][index % 5]} className="stroke-border stroke-2" />
                                                ))}
                                            </Pie>
                                            <ChartTooltip content={<ChartTooltipContent hideLabel indicator="dot" />} />
                                        </PieChart>
                                    </ChartContainer>
                                </div>
                            </div>

                            {/* Sentiment */}
                            <div className="p-6 border-2 border-border rounded-base bg-white shadow-shadow h-full xl:col-span-1 xl:row-span-1 flex flex-col justify-center">
                                <h3 className="font-heading text-xl mb-6 border-b-2 border-border pb-2">{t("charts.sentiment")}</h3>
                                <div className="flex flex-col gap-4">
                                    {analytics.bySentiment.map((item: AnalyticsSentimentDistribution, idx: number) => (
                                        <div key={`${item.name}-${idx}`} className="w-full flex items-center gap-4">
                                            <div className="w-24 text-sm font-medium text-zinc-800 shrink-0">{item.name}</div>
                                            <div className="flex-1 h-6 bg-secondary border-2 border-border rounded-sm relative overflow-hidden">
                                                <div
                                                    className={`h-full border-r-2 border-border ${item.name === 'Negative' ? 'bg-red-400' : item.name === 'Positive' ? 'bg-green-400' : 'bg-main'}`}
                                                    style={{ width: `${item.percentage}%` }}
                                                />
                                                <span className="absolute inset-0 flex items-center justify-center text-xs font-bold pointer-events-none">
                                                    {item.percentage}%
                                                </span>
                                            </div>
                                        </div>
                                    ))}
                                </div>
                            </div>

                            {/* Demographics */}
                            <div className="p-6 border-2 border-border rounded-base bg-white shadow-shadow h-full xl:col-span-1 xl:row-span-1">
                                <h3 className="font-heading text-xl mb-4 border-b-2 border-border pb-2">{t("charts.demographics")}</h3>

                                {/* Segment Distribution */}
                                <div className="h-[200px] w-full mb-4">
                                    <span className="text-sm font-medium text-zinc-500 mb-2 block">{t("charts.segment")}</span>
                                    <ChartContainer config={{ count: { label: "Сегмент" } }} className="h-full w-full">
                                        <PieChart>
                                            <Pie
                                                data={analytics.bySegment}
                                                dataKey="count"
                                                nameKey="name"
                                                cx="50%"
                                                cy="50%"
                                                innerRadius={40}
                                                outerRadius={70}
                                                label={({ payload, percent }) => `${payload?.name} ${((percent || 0) * 100).toFixed(0)}%`}
                                            >
                                                {analytics.bySegment.map((entry: AnalyticsSegmentDistribution, index: number) => (
                                                    <Cell key={`cell-${index}`} fill={['#FCA5A5', '#BEF264', '#93C5FD'][index % 3]} className="stroke-border stroke-2" />
                                                ))}
                                            </Pie>
                                            <ChartTooltip content={<ChartTooltipContent hideLabel indicator="dot" />} />
                                        </PieChart>
                                    </ChartContainer>
                                </div>

                                <div>
                                    <span className="text-sm font-medium text-zinc-500 mb-2 block">{t("charts.language")}</span>
                                    {analytics.byLanguage.map((item: AnalyticsLanguageDistribution, idx: number) => (
                                        <div key={`${item.name}-${idx}`} className="flex justify-between text-sm font-heading mb-1 border-b-2 border-border/20">
                                            <span>{item.name}</span>
                                            <span>{item.percentage}%</span>
                                        </div>
                                    ))}
                                </div>
                            </div>

                            {/* Office Distribution */}
                            {analytics.byOffice && (
                                <div className="p-6 border-2 border-border rounded-base bg-white shadow-shadow h-full xl:col-span-2 xl:row-span-1">
                                    <h3 className="font-heading text-xl mb-4 border-b-2 border-border pb-2 flex items-center justify-between">
                                        <span>{t("charts.officeDistribution")}</span>
                                    </h3>
                                    <div className="w-full mt-4 overflow-y-auto pr-2" style={{ maxHeight: "300px" }}>
                                        <div style={{ height: Math.max(250, analytics.byOffice.length * 50) }}>
                                            <ChartContainer config={{ count: { label: "Тикеты", color: "hsl(var(--primary))" } }} className="h-full w-full">
                                                <BarChart data={[...analytics.byOffice].sort((a, b) => b.count - a.count)} layout="vertical" margin={{ top: 0, right: 30, left: 0, bottom: 0 }}>
                                                    <CartesianGrid strokeDasharray="3 3" horizontal={true} vertical={false} stroke="#e5e7eb" />
                                                    <XAxis type="number" hide />
                                                    <YAxis dataKey="name" type="category" axisLine={false} tickLine={false} tick={{ fill: '#52525b', fontSize: 13, fontWeight: 600 }} width={80} />
                                                    <ChartTooltip cursor={{ fill: '#f4f4f5' }} content={<ChartTooltipContent indicator="line" />} />
                                                    <Bar dataKey="count" fill="#FCA5A5" radius={[0, 4, 4, 0]} className="stroke-border stroke-2" barSize={32} />
                                                </BarChart>
                                            </ChartContainer>
                                        </div>
                                    </div>
                                </div>
                            )}

                            {/* Region Distribution */}
                            {analytics.byRegion && (
                                <div className="p-6 border-2 border-border rounded-base bg-white shadow-shadow h-full xl:col-span-1 xl:row-span-1">
                                    <h3 className="font-heading text-xl mb-4 border-b-2 border-border pb-2 flex items-center justify-between">
                                        <span>{t("charts.regionDistribution")}</span>
                                    </h3>
                                    <div className="w-full mt-4 overflow-y-auto pr-2" style={{ maxHeight: "300px" }}>
                                        <div style={{ height: Math.max(250, analytics.byRegion.length * 50) }}>
                                            <ChartContainer config={{ count: { label: "Тикеты", color: "hsl(var(--primary))" } }} className="h-full w-full">
                                                <BarChart data={[...analytics.byRegion].sort((a, b) => b.count - a.count)} layout="vertical" margin={{ top: 0, right: 30, left: 0, bottom: 0 }}>
                                                    <CartesianGrid strokeDasharray="3 3" horizontal={true} vertical={false} stroke="#e5e7eb" />
                                                    <XAxis type="number" hide />
                                                    <YAxis dataKey="name" type="category" axisLine={false} tickLine={false} tick={{ fill: '#52525b', fontSize: 13, fontWeight: 600 }} width={140} />
                                                    <ChartTooltip cursor={{ fill: '#f4f4f5' }} content={<ChartTooltipContent indicator="line" />} />
                                                    <Bar dataKey="count" fill="#93C5FD" radius={[0, 4, 4, 0]} className="stroke-border stroke-2" barSize={32} />
                                                </BarChart>
                                            </ChartContainer>
                                        </div>
                                    </div>
                                </div>
                            )}

                            {/* City Distribution */}
                            {analytics.byCity && (
                                <div className="p-6 border-2 border-border rounded-base bg-white shadow-shadow h-full xl:col-span-3 xl:row-span-1">
                                    <h3 className="font-heading text-xl mb-4 border-b-2 border-border pb-2 flex items-center justify-between">
                                        <span>{t("charts.cityDistribution")}</span>
                                    </h3>
                                    <div className="w-full mt-4 overflow-y-auto pr-2" style={{ maxHeight: "300px" }}>
                                        <div style={{ height: Math.max(250, analytics.byCity.length * 50) }}>
                                            <ChartContainer config={{ count: { label: "Тикеты", color: "hsl(var(--primary))" } }} className="h-full w-full">
                                                <BarChart data={[...analytics.byCity].sort((a, b) => b.count - a.count)} layout="vertical" margin={{ top: 0, right: 30, left: 0, bottom: 0 }}>
                                                    <CartesianGrid strokeDasharray="3 3" horizontal={true} vertical={false} stroke="#e5e7eb" />
                                                    <XAxis type="number" hide />
                                                    <YAxis dataKey="name" type="category" axisLine={false} tickLine={false} tick={{ fill: '#52525b', fontSize: 13, fontWeight: 600 }} width={160} />
                                                    <ChartTooltip cursor={{ fill: '#f4f4f5' }} content={<ChartTooltipContent indicator="line" />} />
                                                    <Bar dataKey="count" fill="#D8B4FE" radius={[0, 4, 4, 0]} className="stroke-border stroke-2" barSize={32} />
                                                </BarChart>
                                            </ChartContainer>
                                        </div>
                                    </div>
                                </div>
                            )}

                            {/* Manager Distribution */}
                            {analytics.byManager && (
                                <div className="p-6 border-2 border-border rounded-base bg-white shadow-shadow h-full xl:col-span-3 xl:row-span-1">
                                    <h3 className="font-heading text-xl mb-4 border-b-2 border-border pb-2 flex items-center justify-between">
                                        <span>{t("charts.managerDistribution")}</span>
                                    </h3>
                                    <div className="w-full mt-4 overflow-y-auto pr-2" style={{ maxHeight: "300px" }}>
                                        <div style={{ height: Math.max(300, analytics.byManager.length * 50) }}>
                                            <ChartContainer config={{ count: { label: "Тикеты", color: "hsl(var(--primary))" } }} className="h-full w-full">
                                                <BarChart data={[...analytics.byManager].sort((a, b) => b.count - a.count)} layout="vertical" margin={{ top: 0, right: 30, left: 0, bottom: 0 }}>
                                                    <CartesianGrid strokeDasharray="3 3" horizontal={true} vertical={false} stroke="#e5e7eb" />
                                                    <XAxis type="number" hide />
                                                    <YAxis dataKey="name" type="category" axisLine={false} tickLine={false} tick={{ fill: '#52525b', fontSize: 12, fontWeight: 600 }} width={160} />
                                                    <ChartTooltip cursor={{ fill: '#f4f4f5' }} content={<ChartTooltipContent indicator="line" />} />
                                                    <Bar dataKey="count" fill="#BEF264" radius={[0, 4, 4, 0]} className="stroke-border stroke-2" barSize={32} />
                                                </BarChart>
                                            </ChartContainer>
                                        </div>
                                    </div>
                                </div>
                            )}
                        </div>
                    </>
                ) : (
                    <div className="w-full p-8 border-2 border-border shadow-shadow bg-red-100 rounded-base text-red-800 text-center font-medium">
                        {t("failedLoad")}
                    </div>
                )}
            </div>
        </div>
    );
}
