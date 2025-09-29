import { NextRequest } from 'next/server'

export const runtime = 'nodejs'

export async function GET(req: NextRequest) {
  try {
    // Proxy GET to Flask endpoint `/table_data`
    const backendUrl = process.env.BACKEND_URL || 'http://127.0.0.1:5000/table_data'
    
    const res = await fetch(backendUrl, { 
      method: 'GET',
      headers: {
        'Accept': 'application/json',
        'Cache-Control': 'no-cache'
      }
    })
    
    if (!res.ok) {
      const errorText = await res.text().catch(() => 'Unknown error')
      return new Response(`Backend error: ${res.status} ${errorText}`, { 
        status: res.status,
        headers: { 'Content-Type': 'text/plain' }
      })
    }

    // Get the JSON response from backend
    const jsonData = await res.json()
    
    return new Response(JSON.stringify(jsonData), {
      headers: {
        'Content-Type': 'application/json',
        'Cache-Control': 'no-cache, no-store, must-revalidate',
        'Access-Control-Allow-Origin': '*',
        'Access-Control-Allow-Methods': 'GET',
        'Access-Control-Allow-Headers': 'Content-Type'
      }
    })
  } catch (error) {
    console.error('API route error:', error)
    return new Response(`Internal server error: ${error}`, { 
      status: 500,
      headers: { 'Content-Type': 'text/plain' }
    })
  }
}
