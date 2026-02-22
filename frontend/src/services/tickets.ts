import { UploadTicketsResponse, BatchStatusResponse } from "../types/api";


/**
 * Uploads a CSV file and optional images to the real backend for processing.
 */
export async function uploadTicketsCsv(files: File[]): Promise<UploadTicketsResponse> {
  const formData = new FormData();
  
  // Separate the CSV file from the images
  const csvFile = files.find(f => f.name.endsWith('.csv'));
  const imageFiles = files.filter(f => !f.name.endsWith('.csv'));

  if (!csvFile) {
    throw new Error("No CSV file provided. Please select a .csv file.");
  }

  // Exact contract requirements:
  // - file: tickets.csv (обязательно)
  formData.append("file", csvFile);

  // - attachments: image.png (опционально)
  imageFiles.forEach((file) => {
      formData.append("attachments", file);
  });

  const response = await fetch(`/api/tickets/upload`, {
    method: "POST",
    body: formData,
  });

  if (!response.ok) {
    throw new Error(`Failed to upload files: ${response.statusText}`);
  }

  return response.json();
}

/**
 * Fetches the current processing status of a ticket batch.
 */
export async function getBatchStatus(batchId: string): Promise<BatchStatusResponse> {
  const response = await fetch(`/api/tickets/batch/${batchId}/status`);
  
  if (!response.ok) {
    throw new Error(`Failed to fetch batch status: ${response.statusText}`);
  }

  return response.json();
}
