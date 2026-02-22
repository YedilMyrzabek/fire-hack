export type TicketAIAnalysis = {
  type: string;
  sentiment: string;
  priority: number;
  language: string;
  summary: string;
  recommendation?: string;
};

export type TicketAssignment = {
  managerId?: number;
  managerName: string;
  managerPosition?: string;
  managerSkills?: string[];
  office: string;
  managerCurrentWorkload?: number;
  reason?: string;
};

export type TicketClient = {
  guid: string;
  gender: string;
  birthDate: string;
  segment: "Mass" | "VIP" | "Priority" | string;
};

export type TicketAddress = {
  country: string;
  region: string;
  city: string;
  street: string;
  building: string;
  latitude?: number;
  longitude?: number;
};

export type ProcessedTicket = {
  id: string; // GUID
  client: TicketClient;
  address: TicketAddress;
  description: string;
  attachments: string[]; // Updated to match array contract
  status: "completed" | "pending" | "in_progress" | string;
  createdAt?: string;
  processedAt?: string;
  processingTimeMs?: number;

  // New Nested fields
  aiAnalysis: TicketAIAnalysis;
  assignment: TicketAssignment;
};

export type TicketListItem = {
  id: string;
  clientGuid: string;
  gender: string;
  birthDate: string;
  segment: string;
  description: string;
  country: string;
  region: string;
  city: string;
  street: string;
  building: string;
  status: string;
  createdAt?: string;
  processedAt?: string;
  processingTimeMs?: number;
  aiAnalysis: TicketAIAnalysis;
  geo?: {
    lat: number;
    lon: number;
    normalizedCity: string;
    confidence: string;
  };
  assignment: TicketAssignment;
  attachments?: string[];
};

export type TicketFilters = {
  page?: number;
  pageSize?: number;
  status?: string;
  office?: string;
  type?: string;
  segment?: string;
  sentiment?: string;
  language?: string;
  managerId?: number;
};

// Contract for GET /api/tickets
export type PaginatedTicketsResponse = {
  items: TicketListItem[];
  pagination: {
    page: number;
    pageSize: number;
    totalItems: number;
    totalPages: number;
    hasNext?: boolean;
    hasPrev?: boolean;
  };
};

// Response for POST /api/tickets/upload
export type UploadTicketsResponse = {
  batchId: string;
  totalTickets: number;
  ticketsWithAttachments: number;
  attachmentsUploaded: number;
  status: "processing" | "completed" | "failed" | string;
  message: string;
};

// Response for GET /api/tickets/batch/{batchId}/status
export type BatchStatusResponse = {
  batchId: string;
  total: number;
  processed: number;
  failed: number;
  pending: number;
  progress: number;
  status: "processing" | "completed" | "failed" | string;
};

// Map API Types
export type OfficeMarker = {
  id: string;
  name: string;
  address: string;
  lat: number;
  lon: number;
};

export type TicketMarker = {
  id: string;
  category: string;
  status: string;
  address: string;
  lat: number;
  lon: number;
  priority?: number;
};

export type MapMarkerResponse = {
  offices: OfficeMarker[];
  tickets: TicketMarker[];
};

export * from "./analytics";
export * from "./managers";
