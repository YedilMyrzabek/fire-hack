import { useQuery } from "@tanstack/react-query";
import { getManagers } from "@/services/managers";
import { ManagersFilters } from "@/types/managers";

export const MANAGERS_QUERY_KEY = ["managers"];

export function useManagers(filters?: ManagersFilters) {
  return useQuery({
    queryKey: [...MANAGERS_QUERY_KEY, filters],
    queryFn: () => getManagers(filters),
    staleTime: 60 * 1000,
  });
}
