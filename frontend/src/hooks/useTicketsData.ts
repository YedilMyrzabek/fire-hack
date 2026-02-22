import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { UploadTicketsResponse, MapMarkerResponse } from "@/types/api";
import { uploadTicketsCsv } from "@/services/tickets";

const DATA_QUERY_KEY = ["processedTicketsData"];

// Custom hook to read the processed data from query cache anywhere in the app
export function useProcessedTicketsData() {
  return useQuery<UploadTicketsResponse | null>({
    queryKey: DATA_QUERY_KEY,
    // We don't actually fetch this from an API on load. 
    // It is only populated by the mutation below.
    queryFn: () => null, 
    staleTime: Infinity, // Keep data fresh as long as the session lives
  });
}

// Custom hook to upload the CSV and set the query cache
export function useUploadTickets() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (files: File[]) => uploadTicketsCsv(files),
    onSuccess: (data) => {
      // Manually set the query data so components using `useProcessedTicketsData` 
      // will instantly re-render with the new data.
      queryClient.setQueryData(DATA_QUERY_KEY, data);
    },
  });
}

export function useMapMarkers() {
  return useQuery({
    queryKey: ["mapMarkers"],
    queryFn: async () => {
      const res = await fetch("/api/map/markers");
      if (!res.ok) throw new Error("Failed to fetch map markers");
      return res.json() as Promise<MapMarkerResponse>;
    },
    refetchInterval: 10000, // Auto-refresh map data every 10 seconds
  });
}
