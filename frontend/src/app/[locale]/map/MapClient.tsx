"use client"

import { YMaps, Map, Placemark, ZoomControl } from "@pbe/react-yandex-maps";
import { useMapMarkers } from "@/hooks/useTicketsData";
import { OfficeMarker, TicketMarker } from "@/types/api";
import { useTheme } from "next-themes";
import { useEffect, useState } from "react";

export default function MapClient() {
    const { data: markersData, isLoading } = useMapMarkers();
    const { theme } = useTheme();
    const [mounted, setMounted] = useState(false);

    useEffect(() => {
        setMounted(true);
    }, []);

    if (!mounted) return null;

    if (isLoading) {
        return (
            <div className="w-full h-full flex items-center justify-center bg-secondary-background">
                <span className="animate-pulse font-heading text-xl text-zinc-500">Загрузка карты...</span>
            </div>
        );
    }

    const defaultState = {
        center: [51.169392, 71.449074], // Default to Astana, Kazakhstan
        zoom: 5,
        controls: []
    };

    // Note: To have a truly dark theme on Yandex Maps, normally customization of the map layout is required.
    // For now we rely on standard Yandex Maps implementation and custom point colors.

    return (
        <div className="w-full h-full relative">
            <YMaps query={{ apikey: process.env.NEXT_PUBLIC_YANDEX_API || process.env.YANDEX_API || "605367b9-2528-4637-a457-9d93ec9bee9f" }}>
                <Map
                    defaultState={defaultState}
                    className="w-full h-full"
                    modules={["control.ZoomControl"]}
                >
                    {(markersData?.offices || []).map((office: OfficeMarker) => (
                        <Placemark
                            key={office.id}
                            geometry={[office.lat, office.lon]}
                            properties={{
                                hintContent: office.name,
                                balloonContentHeader: `<strong style="font-family: inherit;">${office.name}</strong>`,
                                balloonContentBody: `<p style="font-family: inherit;">${office.address}</p>`,
                            }}
                            options={{
                                preset: "islands#blueDotIcon",
                                iconColor: "#3b82f6" // Neobrutalism blue for office
                            }}
                        />
                    ))}

                    {(markersData?.tickets || []).filter((t: TicketMarker) => t.lat && t.lon).map((ticket: TicketMarker) => {
                        // Decide color based on ticket priority
                        let color = "#9ca3af"; // Gray if undefined
                        if (ticket.priority === 3) color = "#ef4444"; // Red for High
                        if (ticket.priority === 2) color = "#eab308"; // Yellow for Medium
                        if (ticket.priority === 1) color = "#22c55e"; // Green for Low

                        return (
                            <Placemark
                                key={ticket.id}
                                geometry={[ticket.lat, ticket.lon]}
                                properties={{
                                    hintContent: `Заявка: ${ticket.category}`,
                                    balloonContentHeader: `<strong style="font-family: inherit;">Тикет: ${ticket.category}</strong>`,
                                    balloonContentBody: `<div style="font-family: inherit; margin-top: 5px;">
                                    <p><b>Приоритет:</b> ${ticket.priority || 'Н/Д'}</p>
                                    <p><b>Адрес:</b> ${ticket.address}</p>
                                </div>`,
                                }}
                                options={{
                                    preset: "islands#circleIcon",
                                    iconColor: color
                                }}
                            />
                        );
                    })}
                    <ZoomControl options={{ position: { right: 10, top: 108 } }} />
                </Map>
            </YMaps>

            {/* Legend */}
            <div className="absolute h-fit top-6 left-6 md:auto md:bottom-6 md:left-6 bg-white border-2 border-border shadow-shadow p-4 rounded-base z-10 flex flex-col gap-3 min-w-[200px]">
                <h4 className="font-heading text-sm text-zinc-800 border-b-2 border-border/20 pb-1">Легенда карты</h4>

                <div className="flex items-center gap-2">
                    <div className="w-4 h-4 rounded-full bg-blue-500 border-2 border-primary shadow-sm"></div>
                    <span className="text-xs font-bold text-zinc-700">Офисы компании</span>
                </div>

                <div className="w-full h-px bg-border/30 my-1"></div>
                <span className="text-xs font-bold text-zinc-700">Приоритет заявок:</span>

                <div className="flex items-center gap-2">
                    <div className="w-3 h-3 rounded-full bg-red-500 border border-primary shadow-sm"></div>
                    <span className="text-xs font-medium text-zinc-600">Критичный</span>
                </div>

                <div className="flex items-center gap-2">
                    <div className="w-3 h-3 rounded-full bg-yellow-500 border border-primary shadow-sm"></div>
                    <span className="text-xs font-medium text-zinc-600">Средний</span>
                </div>

                <div className="flex items-center gap-2">
                    <div className="w-3 h-3 rounded-full bg-green-500 border border-primary shadow-sm"></div>
                    <span className="text-xs font-medium text-zinc-600">Низкий</span>
                </div>

                <div className="flex items-center gap-2">
                    <div className="w-3 h-3 rounded-full bg-zinc-400 border border-primary shadow-sm"></div>
                    <span className="text-xs font-medium text-zinc-600">Не задан</span>
                </div>
            </div>
        </div>
    );
}
