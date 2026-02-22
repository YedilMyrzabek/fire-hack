import { ManagersResponse, ManagersFilters } from "@/types/managers";


export async function getManagers(filters?: ManagersFilters): Promise<ManagersResponse> {
  const params = new URLSearchParams();
  
  if (filters?.office && filters.office !== "ALL") {
    params.append("office", filters.office);
  }

  const response = await fetch(`/api/managers?${params.toString()}`);
  
  if (!response.ok) {
    throw new Error(`Failed to fetch managers: ${response.statusText}`);
  }

  return response.json();
}
