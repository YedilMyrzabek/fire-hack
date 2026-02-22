import { useQuery } from "@tanstack/react-query";
import { PaginatedTicketsResponse, TicketFilters } from "@/types/api";


const fetchTickets = async (filters: TicketFilters): Promise<PaginatedTicketsResponse> => {
  const params = new URLSearchParams();
  
  Object.entries(filters).forEach(([key, value]) => {
    if (value !== undefined && value !== null && value !== "") {
      params.append(key, String(value));
    }
  });

  const res = await fetch(`/api/tickets?${params.toString()}`);
  
  if (!res.ok) {
    throw new Error(`Failed to fetch tickets: ${res.statusText}`);
  }
  
  return res.json();
};

export function useTickets(filters: TicketFilters) {
  return useQuery({
    queryKey: ["tickets", filters],
    queryFn: () => fetchTickets(filters),
  });
}
