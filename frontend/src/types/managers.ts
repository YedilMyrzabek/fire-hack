export type ManagerItem = {
  id: number;
  name: string;
  position: string;
  office: string;
  skills: string[];
  currentWorkload: number;
  ticketsToday: number;
};

export type ManagersResponse = {
  items: ManagerItem[];
  totalCount: number;
};

export type ManagersFilters = {
  office?: string;
};
