"use client";

import { useState, useMemo } from "react";
import { useTickets } from "@/hooks/useTickets";
import { DataTable } from "@/components/ui/data-table";
import { getColumns } from "../dashboard/columns";
import { Button } from "@/components/ui/button";
import {
    Pagination,
    PaginationContent,
    PaginationItem,
    PaginationNext,
    PaginationPrevious,
} from "@/components/ui/pagination";
import { useTranslations } from "next-intl";
import { TicketFilters } from "@/types/api";
import { Skeleton } from "@/components/ui/skeleton";
import {
    Select,
    SelectContent,
    SelectItem,
    SelectTrigger,
    SelectValue,
} from "@/components/ui/select";

export default function TicketsClient() {
    const [filters, setFilters] = useState<TicketFilters>({
        page: 1,
        pageSize: 20
    });
    const { data, isLoading, error } = useTickets(filters);
    const t = useTranslations("tickets.ticketsList");
    const tTable = useTranslations("tickets.ticketsList.table");

    const columns = useMemo(() => getColumns(tTable), [tTable]);

    const handleFilterChange = (key: keyof TicketFilters, value: string) => {
        setFilters(prev => ({
            ...prev,
            [key]: value === "ALL" || value === "" ? undefined : value,
            page: 1 // Reset to first page when filtering
        }));
    };

    if (error) {
        return (
            <div className="w-full flex flex-col items-center justify-center gap-4 mt-20">
                <h2 className="font-heading text-xl text-red-500">{t("error")}</h2>
                <p className="text-zinc-500 text-sm">{t("errorDesc")}</p>
                <Button onClick={() => window.location.reload()}>{t("retry")}</Button>
            </div>
        );
    }

    return (
        <div className="w-full flex gap-8">
            <div className="w-full border-2 border-border shadow-shadow bg-background p-6 rounded-base flex flex-col gap-4">
                <div className="flex items-center justify-between">
                    <h2 className="font-heading text-xl">{t("title")}</h2>
                    <div className="text-sm border-2 border-border bg-secondary px-3 py-1 rounded-base font-medium">
                        {data ? t("paginationMeta", { page: data.pagination.page, totalPages: data.pagination.totalPages, total: data.pagination.totalItems }) : <Skeleton className="h-5 w-48" />}
                    </div>
                </div>

                {/* Filters Bar */}
                <div className="flex flex-wrap gap-4 py-4 border-b-2 border-border/50">
                    <div className="flex flex-col gap-1 text-sm font-medium text-zinc-600">
                        {t("filters.status")}
                        <Select
                            value={filters.status || "ALL"}
                            onValueChange={(value) => handleFilterChange("status", value)}
                        >
                            <SelectTrigger className="w-[180px] bg-white">
                                <SelectValue placeholder={t("filters.allStatuses")} />
                            </SelectTrigger>
                            <SelectContent>
                                <SelectItem value="ALL">{t("filters.allStatuses")}</SelectItem>
                                <SelectItem value="pending">{t("filters.pending")}</SelectItem>
                                <SelectItem value="processing">{t("filters.processing")}</SelectItem>
                                <SelectItem value="completed">{t("filters.completed")}</SelectItem>
                                <SelectItem value="failed">{t("filters.failed")}</SelectItem>
                            </SelectContent>
                        </Select>
                    </div>

                    <div className="flex flex-col gap-1 text-sm font-medium text-zinc-600">
                        {t("filters.type")}
                        <Select
                            value={filters.type || "ALL"}
                            onValueChange={(value) => handleFilterChange("type", value)}
                        >
                            <SelectTrigger className="w-[180px] bg-white">
                                <SelectValue placeholder={t("filters.allTypes")} />
                            </SelectTrigger>
                            <SelectContent>
                                <SelectItem value="ALL">{t("filters.allTypes")}</SelectItem>
                                <SelectItem value="Жалоба">Жалоба</SelectItem>
                                <SelectItem value="Консультация">Консультация</SelectItem>
                                <SelectItem value="Смена данных">Смена данных</SelectItem>
                                <SelectItem value="Претензия">Претензия</SelectItem>
                            </SelectContent>
                        </Select>
                    </div>

                    <div className="flex flex-col gap-1 text-sm font-medium text-zinc-600">
                        {t("filters.office")}
                        <Select
                            value={filters.office || "ALL"}
                            onValueChange={(value) => handleFilterChange("office", value)}
                        >
                            <SelectTrigger className="w-[180px] bg-white">
                                <SelectValue placeholder={t("filters.allOffices")} />
                            </SelectTrigger>
                            <SelectContent>
                                <SelectItem value="ALL">{t("filters.allOffices")}</SelectItem>
                                <SelectItem value="Алматы">Алматы</SelectItem>
                                <SelectItem value="Астана">Астана</SelectItem>
                                <SelectItem value="Шымкент">Шымкент</SelectItem>
                                <SelectItem value="Караганда">Караганда</SelectItem>
                            </SelectContent>
                        </Select>
                    </div>

                    <div className="flex flex-col gap-1 text-sm font-medium text-zinc-600">
                        {t("filters.segment")}
                        <Select
                            value={filters.segment || "ALL"}
                            onValueChange={(value) => handleFilterChange("segment", value)}
                        >
                            <SelectTrigger className="w-[180px] bg-white">
                                <SelectValue placeholder={t("filters.allSegments")} />
                            </SelectTrigger>
                            <SelectContent>
                                <SelectItem value="ALL">{t("filters.allSegments")}</SelectItem>
                                <SelectItem value="Mass">Mass</SelectItem>
                                <SelectItem value="VIP">VIP</SelectItem>
                                <SelectItem value="Priority">Priority</SelectItem>
                            </SelectContent>
                        </Select>
                    </div>

                    <div className="flex flex-col gap-1 text-sm font-medium text-zinc-600">
                        {t("filters.sentiment")}
                        <Select
                            value={filters.sentiment || "ALL"}
                            onValueChange={(value) => handleFilterChange("sentiment", value)}
                        >
                            <SelectTrigger className="w-[180px] bg-white">
                                <SelectValue placeholder={t("filters.allSentiments")} />
                            </SelectTrigger>
                            <SelectContent>
                                <SelectItem value="ALL">{t("filters.allSentiments")}</SelectItem>
                                <SelectItem value="Позитивный">Позитивный</SelectItem>
                                <SelectItem value="Нейтральный">Нейтральный</SelectItem>
                                <SelectItem value="Негативный">Негативный</SelectItem>
                            </SelectContent>
                        </Select>
                    </div>

                    <div className="flex flex-col gap-1 text-sm font-medium text-zinc-600">
                        {t("filters.language")}
                        <Select
                            value={filters.language || "ALL"}
                            onValueChange={(value) => handleFilterChange("language", value)}
                        >
                            <SelectTrigger className="w-[180px] bg-white">
                                <SelectValue placeholder={t("filters.allLanguages")} />
                            </SelectTrigger>
                            <SelectContent>
                                <SelectItem value="ALL">{t("filters.allLanguages")}</SelectItem>
                                <SelectItem value="RU">RU</SelectItem>
                                <SelectItem value="KZ">KZ</SelectItem>
                                <SelectItem value="ENG">ENG</SelectItem>
                            </SelectContent>
                        </Select>
                    </div>
                </div>

                {isLoading || !data ? (
                    <div className="w-full space-y-3 mt-4">
                        <Skeleton className="h-12 w-full" />
                        <Skeleton className="h-16 w-full" />
                        <Skeleton className="h-16 w-full" />
                        <Skeleton className="h-16 w-full" />
                        <Skeleton className="h-16 w-full" />
                    </div>
                ) : (
                    <DataTable columns={columns} data={data.items} />
                )}

                {/* Pagination Controls */}
                {data && (
                    <div className="mt-4">
                        <Pagination>
                            <PaginationContent>
                                <PaginationItem>
                                    <PaginationPrevious
                                        href="#"
                                        onClick={(e) => {
                                            e.preventDefault();
                                            if (data.pagination.hasPrev || (filters.page && filters.page > 1)) {
                                                setFilters(p => ({ ...p, page: (p.page || 1) - 1 }));
                                            }
                                        }}
                                        className={!data.pagination.hasPrev && filters.page === 1 ? "opacity-50 pointer-events-none" : "cursor-pointer"}
                                    />
                                </PaginationItem>

                                <PaginationItem>
                                    <span className="text-sm font-medium px-4">
                                        {t("paginationSimple", { page: data.pagination.page, totalPages: data.pagination.totalPages })}
                                    </span>
                                </PaginationItem>

                                <PaginationItem>
                                    <PaginationNext
                                        href="#"
                                        onClick={(e) => {
                                            e.preventDefault();
                                            if (data.pagination.hasNext || (filters.page && filters.page < data.pagination.totalPages)) {
                                                setFilters(p => ({ ...p, page: (p.page || 1) + 1 }));
                                            }
                                        }}
                                        className={!data.pagination.hasNext && filters.page === data.pagination.totalPages ? "opacity-50 pointer-events-none" : "cursor-pointer"}
                                    />
                                </PaginationItem>
                            </PaginationContent>
                        </Pagination>
                    </div>
                )}
            </div>
        </div>
    );
}
