'use server';

import type { ReportData } from '@/lib/types';

const BACKEND_URL = 'http://127.0.0.1:5000';

export async function extractInsightsAction(
  formData: FormData
): Promise<{ success: true; data: ReportData } | { success: false; error: string }> {

  // The URL for your Python (Flask/FastAPI) backend.
  const REQUEST_URL = `${BACKEND_URL}/process_data`;

  const url = formData.get('url') as string | null;
  const file = formData.get('file') as File | null;

  let requestBody;
  const headers: Record<string, string> = {};
  
  if (file && file.size > 0) {
    // If there's a file, send it as multipart/form-data.
    // The `fetch` API in Next.js can handle FormData directly.
    requestBody = formData;
  } else if (url) {
    // If there's a URL, send it as JSON.
    requestBody = JSON.stringify({ url });
    headers['Content-Type'] = 'application/json';
  } else {
    // For demonstration, fallback to sending empty data to trigger the backend.
    // In a real app, you might want more robust validation here.
    requestBody = JSON.stringify({ url: "https://example.com" });
    headers['Content-Type'] = 'application/json';
  }
  
  try {
    // Step 1: kick off processing
    const response = await fetch(REQUEST_URL, {
      method: 'POST',
      headers: headers,
      body: requestBody,
    });

    if (!response.ok) {
      const errorText = await response.text();
      throw new Error(`Python backend failed: ${response.status} ${errorText}`);
    }

    // Return an empty report shell; the page will fetch and display each part separately.
    const emptyReport: ReportData = {
      summary: { summary: '' },
      attackpatterns: { patterns: '' },
      tags: [],
      structuredData: { report: [] },
    };
    return { success: true, data: emptyReport };
  } catch (error) {
    console.error('Error calling Python backend:', error);
    // Provide a helpful error message if the Python backend is not running.
    if (error instanceof TypeError && error.message.includes('fetch failed')) {
       return { success: false, error: 'Could not connect to the Python backend. Please ensure your Flask/Python server is running and accessible.' };
    }
    return { success: false, error: 'An unexpected error occurred while communicating with the backend.' };
  }
}

export async function saveAtomicOrderingAction(
  atomic_ordering: string[] | any[],
  action: 'save' | 'download',
): Promise<
  | { success: true }
  | { success: true; fileName: string; contentType: string; fileBase64: string }
  | { success: false; error: string }
> {
  try {
    if (action === 'save') {
      const REQUEST_URL = `${BACKEND_URL}/adversaries`;
      const response = await fetch(REQUEST_URL, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ atomic_ordering }),
      });
      if (!response.ok) {
        const errorText = await response.text();
        throw new Error(`Python backend failed to save order: ${response.status} ${errorText}`);
      }
      await response.json().catch(() => ({}));
      return { success: true };
    }

    // action === 'download'
    const REQUEST_URL = `${BACKEND_URL}/download_profile`;
    const payload = { atomic_ordering };
    const response = await fetch(REQUEST_URL, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    if (!response.ok) {
      const errorText = await response.text().catch(() => '');
      throw new Error(`Python backend failed to download profile: ${response.status} ${errorText}`);
    }
    const arrayBuffer = await response.arrayBuffer();
    const fileBase64 = Buffer.from(arrayBuffer).toString('base64');
    const contentType = response.headers.get('content-type') || 'application/json';
    const disposition = response.headers.get('content-disposition') || '';
    const nameMatch = disposition.match(/filename="?([^";]+)"?/);
    const fileName = nameMatch ? nameMatch[1] : `adversary-profile-${new Date().toISOString().split('T')[0]}.json`;
    return { success: true, fileName, contentType, fileBase64 };
  } catch (error) {
    console.error('Error in saveAtomicOrderingAction:', error);
    if (error instanceof TypeError && error.message.includes('fetch failed')) {
      return { success: false, error: 'Could not connect to the Python backend. Please ensure your server is running.' };
    }
    return { success: false, error: 'An unexpected error occurred while processing your request.' };
  }
}
