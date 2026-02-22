"use client";

import { ProcessedTicket, TicketListItem } from "@/types/api";
import { Badge } from "@/components/ui/badge";
import { Separator } from "@/components/ui/separator";
import { ScrollArea } from "@/components/ui/scroll-area";
import {
    Sheet,
    SheetContent,
    SheetDescription,
    SheetHeader,
    SheetTitle,
    SheetTrigger,
} from "@/components/ui/sheet";
import { Button } from "@/components/ui/button";
import { EyeIcon } from "lucide-react";
import { useTranslations } from "next-intl";

interface TicketDetailsSheetProps {
    ticket: ProcessedTicket | TicketListItem;
}

export function TicketDetailsSheet({ ticket }: TicketDetailsSheetProps) {
    const t = useTranslations("tickets.ticketDetails");

    return (
        <Sheet>
            <SheetTrigger asChild>
                <Button variant="neutral" size="sm" className="gap-2 cursor-pointer">
                    <EyeIcon className="h-4 w-4" /> View
                </Button>
            </SheetTrigger>
            <SheetContent className="w-[400px] sm:w-[540px] sm:max-w-[100vw] overflow-hidden flex flex-col p-0 bg-background border-l-2 border-border shadow-shadow">
                <SheetHeader className="p-4 bg-main border-b-2 border-border">
                    <SheetTitle className="font-heading text-xl text-main-foreground flex items-end gap-6">
                        <span>{t("title")}</span>
                        <span className="text-sm font-base opacity-75">#{ticket.id.slice(0, 8)}</span>
                    </SheetTitle>
                    <SheetDescription className="text-main-foreground opacity-90">
                        Full information and AI analysis for this request.
                    </SheetDescription>
                </SheetHeader>

                <ScrollArea className="flex-1 min-h-0">
                    <div className="flex flex-col gap-4 p-4">

                        {/* AI Analysis Section */}
                        <div className="flex flex-col gap-3 p-4 bg-secondary border-2 border-border rounded-base">
                            <h3 className="font-heading text-lg">{t("aiSummary")}</h3>
                            <div className="grid grid-cols-2 gap-4 text-sm">
                                <div>
                                    <span className="font-heading block mb-1">{t("category")}</span>
                                    <Badge variant="outline">{ticket.aiAnalysis?.type || "Unknown"}</Badge>
                                </div>
                                <div>
                                    <span className="font-heading block mb-1">{t("sentiment")}</span>
                                    <Badge
                                        className={
                                            ticket.aiAnalysis?.sentiment === "Positive"
                                                ? "bg-green-400 text-black"
                                                : ticket.aiAnalysis?.sentiment === "Negative"
                                                    ? "bg-red-400 text-black"
                                                    : "bg-gray-400 text-black"
                                        }
                                    >{ticket.aiAnalysis?.sentiment || "Neutral"}</Badge>
                                </div>
                                <div>
                                    <span className="font-heading block mb-1">{t("priority")} Score</span>
                                    <span className="font-heading text-lg">{ticket.aiAnalysis?.priority || 0} / 10</span>
                                </div>
                                <div>
                                    <span className="font-heading block mb-1">{t("language")}</span>
                                    <span className="font-heading text-lg">{ticket.aiAnalysis?.language || "Unknown"}</span>
                                </div>
                            </div>
                            <Separator className="bg-border my-2" />
                            <div>
                                <span className="font-heading block mb-1">AI Summary</span>
                                <p className="text-zinc-600 dark:text-zinc-400 italic">"{ticket.aiAnalysis?.summary || "No summary"}"</p>
                            </div>
                            {ticket.aiAnalysis?.recommendation && (
                                <div className="mt-2">
                                    <span className="font-heading block mb-1 text-main">Recommendation</span>
                                    <p className="text-sm font-medium">✨ {ticket.aiAnalysis.recommendation}</p>
                                </div>
                            )}
                        </div>

                        {/* Client Info Section */}
                        <div className="flex flex-col gap-3">
                            <h3 className="font-heading text-lg">{t("clientDetails")}</h3>
                            <div className="grid grid-cols-2 gap-4 text-sm font-base">
                                <div>
                                    <span className="text-zinc-500 block">{t("gender")}</span>
                                    {/* Handle both nested and flattened structures */}
                                    <span className="font-medium">{('client' in ticket ? ticket.client?.gender : ticket.gender) || "—"}</span>
                                </div>
                                <div>
                                    <span className="text-zinc-500 block">{t("segment")}</span>
                                    <Badge variant="default">{('client' in ticket ? ticket.client?.segment : ticket.segment) || "—"}</Badge>
                                </div>
                                <div>
                                    <span className="text-zinc-500 block">{t("birthDate")}</span>
                                    <span className="font-medium">{('client' in ticket ? ticket.client?.birthDate : ticket.birthDate) || "—"}</span>
                                </div>
                            </div>

                            <div className="mt-2 text-sm">
                                <span className="text-zinc-500 block mb-1">{t("location")}</span>
                                <p className="font-medium">
                                    {('address' in ticket
                                        ? [ticket.address?.country, ticket.address?.region, ticket.address?.city, ticket.address?.street, ticket.address?.building]
                                        : [ticket.country, ticket.region, ticket.city, ticket.street, ticket.building]
                                    )
                                        .filter(Boolean)
                                        .join(", ") || "—"}
                                </p>
                            </div>
                            <div className="flex flex-col gap-3 mt-4">
                                <h3 className="font-heading text-lg">{t("assignment")}</h3>
                                <div className="p-4 bg-muted border-2 border-border rounded-base flex flex-col gap-4">
                                    <div className="flex items-center justify-between">
                                        <div className="flex flex-col">
                                            <span className="text-sm text-zinc-500">Assigned Manager</span>
                                            <span className="font-heading text-lg flex flex-col">
                                                {ticket.assignment?.managerName || t("unassigned")}
                                                {ticket.assignment?.managerPosition && (
                                                    <span className="text-xs text-zinc-500 font-normal">{ticket.assignment.managerPosition}</span>
                                                )}
                                            </span>
                                        </div>
                                        <div className="flex flex-col text-right">
                                            <span className="text-sm text-zinc-500">Office Location</span>
                                            <span className="font-heading text-lg">{ticket.assignment?.office || "—"}</span>
                                        </div>
                                    </div>

                                    {ticket.assignment?.managerSkills && ticket.assignment.managerSkills.length > 0 && (
                                        <div>
                                            <span className="text-xs text-zinc-500 block mb-1">Manager Skills</span>
                                            <div className="flex gap-2 flex-wrap">
                                                {ticket.assignment.managerSkills.map(skill => (
                                                    <Badge key={skill} variant="outline" className="px-1.5 py-0 min-h-0 text-[10px]">{skill}</Badge>
                                                ))}
                                            </div>
                                        </div>
                                    )}

                                    {ticket.assignment?.reason && (
                                        <div className="mt-1 pt-3 border-t-2 border-border/50">
                                            <span className="text-xs text-zinc-500 block mb-1">Assignment Reason</span>
                                            <p className="text-sm italic text-zinc-700">"{ticket.assignment.reason}"</p>
                                        </div>
                                    )}
                                </div>
                            </div>
                        </div>

                        <Separator className="bg-border" />

                        {/* Original Request Section */}
                        <div className="flex flex-col gap-3">
                            <h3 className="font-heading text-lg">{t("description")}</h3>
                            <div className="p-4 bg-muted border-2 border-border rounded-base text-sm whitespace-pre-wrap">
                                {ticket.description || "No description provided."}
                            </div>
                        </div>

                        {/* Attachments Section */}
                        {ticket.attachments && ticket.attachments.length > 0 && (
                            <div className="flex flex-col gap-3 pb-8">
                                <h3 className="font-heading text-lg">{t("attachments")} ({ticket.attachments.length})</h3>
                                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                                    {ticket.attachments.map((attachment, index) => (
                                        <div key={index} className="p-2 bg-background border-2 border-border border-dashed rounded-base flex items-center justify-center">
                                            <img
                                                src={`/${attachment}`}
                                                alt={`Attachment ${index + 1}`}
                                                className="w-full h-auto rounded-sm object-contain"
                                                onError={(e) => {
                                                    // Fallback mechanism
                                                    (e.target as HTMLImageElement).src = "https://placehold.co/600x400/EEE/31343C?text=" + encodeURIComponent(attachment);
                                                }}
                                            />
                                        </div>
                                    ))}
                                </div>
                            </div>
                        )}

                    </div>
                </ScrollArea>
            </SheetContent>
        </Sheet>
    );
}
