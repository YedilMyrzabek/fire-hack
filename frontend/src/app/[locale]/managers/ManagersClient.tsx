"use client";

import { useState, useMemo } from "react";
import { useManagers } from "@/hooks/useManagers";
import { DataTable } from "@/components/ui/data-table";
import { getManagerColumns } from "./columns";
import { ManagersFilters } from "@/types/managers";
import { useTranslations } from "next-intl";
import { Skeleton } from "@/components/ui/skeleton";
import {
    Select,
    SelectContent,
    SelectItem,
    SelectTrigger,
    SelectValue,
} from "@/components/ui/select";

export default function ManagersClient() {
    const t = useTranslations("managers.managers");
    const tTable = useTranslations("managers.managers.table");
    const [filters, setFilters] = useState<ManagersFilters>({ office: "ALL" });
    const { data, isLoading, error } = useManagers(filters);

    const columns = useMemo(() => getManagerColumns(tTable), [tTable]);

    const handleFilterChange = (office: string) => {
        setFilters({ office });
    };

    if (error) {
        return (
            <div className="w-full flex flex-col items-center justify-center gap-4 mt-20">
                <h2 className="font-heading text-xl text-red-500">{t("error")}</h2>
                <p className="text-zinc-500 text-sm">{t("errorDesc")}</p>
                <button onClick={() => window.location.reload()} className="px-4 py-2 bg-main text-white font-bold border-2 border-border shadow-shadow rounded-base">{t("retry")}</button>
            </div>
        );
    }

    return (
        <div className="w-full flex gap-8">
            <div className="w-full border-2 border-border shadow-shadow bg-background p-6 rounded-base flex flex-col gap-4">
                <div className="flex items-center justify-between">
                    <h2 className="font-heading text-xl">{t("title")}</h2>
                    <div className="text-sm border-2 border-border bg-secondary px-3 py-1 rounded-base font-medium">
                        {data ? t("totalEmployees", { count: data.totalCount }) : <Skeleton className="h-5 w-32" />}
                    </div>
                </div>

                {/* Filters Bar */}
                <div className="flex flex-wrap gap-4 py-4 border-b-2 border-border/50">
                    <div className="flex flex-col gap-1 text-sm font-medium text-zinc-600">
                        {t("filters.office")}
                        <Select
                            value={filters.office || "ALL"}
                            onValueChange={(value) => handleFilterChange(value)}
                        >
                            <SelectTrigger className="w-[180px] bg-white">
                                <SelectValue placeholder={t("filters.allOffices")} />
                            </SelectTrigger>
                            <SelectContent>
                                <SelectItem value="ALL">{t("filters.allOffices")}</SelectItem>
                                <SelectItem value="Актау">Актау</SelectItem>
                                <SelectItem value="Актобе">Актобе</SelectItem>
                                <SelectItem value="Алматы">Алматы</SelectItem>
                                <SelectItem value="Астана">Астана</SelectItem>
                                <SelectItem value="Атырау">Атырау</SelectItem>
                                <SelectItem value="Караганда">Караганда</SelectItem>
                                <SelectItem value="Кокшетау">Кокшетау</SelectItem>
                                <SelectItem value="Костанай">Костанай</SelectItem>
                                <SelectItem value="Кызылорда">Кызылорда</SelectItem>
                                <SelectItem value="Павлодар">Павлодар</SelectItem>
                                <SelectItem value="Петропавловск">Петропавловск</SelectItem>
                                <SelectItem value="Тараз">Тараз</SelectItem>
                                <SelectItem value="Уральск">Уральск</SelectItem>
                                <SelectItem value="Усть-Каменогорск">Усть-Каменогорск</SelectItem>
                                <SelectItem value="Шымкент">Шымкент</SelectItem>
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
            </div>
        </div>
    );
}
