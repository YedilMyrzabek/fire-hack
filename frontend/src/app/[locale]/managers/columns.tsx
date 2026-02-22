import { ColumnDef } from "@tanstack/react-table";
import { ManagerItem } from "@/types/managers";
import { Badge } from "@/components/ui/badge";

export const getManagerColumns = (t: any): ColumnDef<ManagerItem>[] => [
    {
        accessorKey: "id",
        header: t("id"),
        cell: ({ row }) => <span className="font-mono text-xs">{row.getValue("id")}</span>,
    },
    {
        accessorKey: "name",
        header: t("name"),
        cell: ({ row }) => <span className="font-medium">{row.getValue("name")}</span>,
    },
    {
        accessorKey: "position",
        header: t("position"),
    },
    {
        accessorKey: "office",
        header: t("office"),
        cell: ({ row }) => <span className="font-bold">{row.getValue("office")}</span>,
    },
    {
        accessorKey: "skills",
        header: t("skills"),
        cell: ({ row }) => {
            const skills: string[] = row.getValue("skills") || [];
            return (
                <div className="flex flex-wrap gap-1">
                    {skills.map((skill) => (
                        <Badge key={skill} variant="neutral" className="text-[10px] px-1 py-0 min-h-0 bg-white">
                            {skill}
                        </Badge>
                    ))}
                </div>
            );
        },
    },
    {
        accessorKey: "currentWorkload",
        header: t("currentWorkload"),
        cell: ({ row }) => {
            const workload = row.original.currentWorkload;
            let bgColor = "bg-green-100 text-green-800";
            if (workload >= 5) bgColor = "bg-orange-100 text-orange-800";
            if (workload >= 8) bgColor = "bg-red-100 text-red-800";

            return (
                <span className={`inline-flex items-center justify-center px-2 py-1 text-xs font-bold rounded-full ${bgColor}`}>
                    {workload}
                </span>
            );
        },
    },
    {
        accessorKey: "ticketsToday",
        header: t("ticketsToday"),
        cell: ({ row }) => <span className="font-medium">{row.getValue("ticketsToday")}</span>,
    },
];
