import { useEffect, useState } from 'react';
import * as signalR from '@microsoft/signalr';

export type TicketUpdateItem = {
    ticketId: string;
    type: string;
    managerName: string;
    office: string;
    processingTimeMs: number;
    status: 'completed' | 'failed';
    error?: string;
};

export type BatchProgress = {
    processed: number;
    total: number;
    failed: number;
};

export function useTicketUpdates(batchId: string | undefined) {
    const [progress, setProgress] = useState<BatchProgress>({ processed: 0, total: 0, failed: 0 });
    const [tickets, setTickets] = useState<TicketUpdateItem[]>([]);
    const [isCompleted, setIsCompleted] = useState(false);

    useEffect(() => {
        if (!batchId) return;

        const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:5039";
        
        const connection = new signalR.HubConnectionBuilder()
            .withUrl(`${API_BASE_URL}/hubs/tickets?batchId=${batchId}`)
            .withAutomaticReconnect()
            .build();

        // Ticket successfully processed
        connection.on('TicketProcessed', (data: Omit<TicketUpdateItem, 'status'>) => {
            setTickets(prev => [{ ...data, status: 'completed' }, ...prev]);
            setProgress(prev => ({
                ...prev,
                processed: prev.processed + 1
            }));
        });

        // Ticket failed processing
        connection.on('TicketFailed', (data: Omit<TicketUpdateItem, 'status'>) => {
            setTickets(prev => [{ ...data, status: 'failed' }, ...prev]);
            setProgress(prev => ({
                ...prev,
                failed: prev.failed + 1,
                processed: prev.processed + 1
            }));
        });

        // Overall progress update
        connection.on('BatchProgress', (data: { batchId: string } & BatchProgress) => {
            if (data.batchId === batchId) {
                setProgress({
                    processed: data.processed,
                    total: data.total,
                    failed: data.failed || 0
                });
            }
        });

        // Batch processing is finished
        connection.on('BatchCompleted', (data: { batchId: string }) => {
            if (data.batchId === batchId) {
                setIsCompleted(true);
            }
        });

        connection.start().catch((err) => console.error("SignalR Connection Error: ", err));

        return () => {
            connection.stop();
        };
    }, [batchId]);

    return { progress, tickets, isCompleted };
}
