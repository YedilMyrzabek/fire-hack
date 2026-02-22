import { useQuery } from "@tanstack/react-query";
import { getBatchStatus } from "@/services/tickets";

export const BATCH_STATUS_QUERY_KEY = ["batchStatus"];

export function useBatchStatus(batchId: string | undefined, enabled: boolean = true) {
  return useQuery({
    queryKey: [...BATCH_STATUS_QUERY_KEY, batchId],
    queryFn: () => getBatchStatus(batchId!),
    // Poll every 2 seconds if enabled and we have a batch ID
    refetchInterval: (query) => {
        // Stop polling if completed or failed
        const status = query.state.data?.status?.toLowerCase();
        if (status === "completed" || status === "failed") {
            return false;
        }
        return 2000;
    },
    enabled: !!batchId && enabled,
  });
}
