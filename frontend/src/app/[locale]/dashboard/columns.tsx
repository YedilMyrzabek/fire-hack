import { ColumnDef } from "@tanstack/react-table";
import { TicketListItem } from "@/types/api";
import { Badge } from "@/components/ui/badge";
import { TicketDetailsSheet } from "@/components/tickets/TicketDetailsSheet";

export const getColumns = (t: any): ColumnDef<TicketListItem>[] => [
    {
        accessorKey: "id",
        header: t("id"),
        cell: ({ row }) => {
            const id = row.getValue("id") as string;
            return <span className="text-xs font-mono">{id.substring(0, 8)}...</span>;
        }
    },
    {
        accessorKey: "aiAnalysis.type",
        header: t("type"),
        cell: ({ row }) => {
            const typeValue = row.original.aiAnalysis?.type || "Unknown";
            return <Badge variant="neutral">{typeValue}</Badge>;
        },
    },
    {
        accessorKey: "aiAnalysis.sentiment",
        header: t("sentiment"),
        cell: ({ row }) => {
            const sentiment = row.original.aiAnalysis?.sentiment || "Neutral";
            return (
                <Badge
                    className={
                        sentiment === "Positive"
                            ? "bg-green-400 text-black"
                            : sentiment === "Negative"
                                ? "bg-red-400 text-black"
                                : "bg-gray-400 text-black"
                    }
                >
                    {sentiment}
                </Badge>
            );
        },
    },
    {
        accessorKey: "aiAnalysis.priority",
        header: t("priority"),
        cell: ({ row }) => {
            const priority = row.original.aiAnalysis?.priority || 0;
            return (
                <span className="font-heading">
                    {priority} / 10
                </span>
            );
        },
    },
    {
        accessorKey: "aiAnalysis.summary",
        header: t("summary"),
        cell: ({ row }) => {
            const summary = row.original.aiAnalysis?.summary || "";
            return <div className="text-sm max-w-[350px] whitespace-normal wrap-break-word leading-relaxed">{summary}</div>;
        },
    },
    {
        accessorKey: "assignment.managerName",
        header: t("assignedTo"),
        cell: ({ row }) => {
            const manager = row.original.assignment?.managerName;
            return manager ? <Badge variant="default">{manager}</Badge> : t("unassigned");
        },
    },
    {
        id: "actions",
        cell: ({ row }) => {
            const ticket = row.original;
            return (
                <div className="flex justify-end pr-4">
                    <TicketDetailsSheet ticket={ticket} />
                </div>
            );
        },
    },
];
