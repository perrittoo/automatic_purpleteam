import { NextRequest } from 'next/server'

export const runtime = 'nodejs'

export async function GET(req: NextRequest) {
  try {
    // Proxy GET to Flask streaming endpoint `/adversary_attack_pattern`
    const backendUrl = process.env.BACKEND_ATTACK_PATTERN_STREAM_URL || 'http://127.0.0.1:5000/adversary_attack_pattern'

    const res = await fetch(backendUrl, {
      method: 'GET',
      headers: {
        'Accept': 'text/plain',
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

    // Check if backend returned JSON (cached data) or stream
    const contentType = res.headers.get('content-type')
    if (contentType && contentType.includes('application/json')) {
      // Pass through JSON response directly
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
    }

    if (!res.body) {
      return new Response('No response body from backend', {
        status: 502,
        headers: { 'Content-Type': 'text/plain' }
      })
    }

    // Create a proper streaming response
    const { readable, writable } = new TransformStream()

    // Pipe the backend response to our writable stream
    res.body.pipeTo(writable).catch((error) => {
      if (error && (error.name === 'AbortError' || String(error).includes('aborted'))) {
        // Ignore expected aborts (client disconnected)
        return
      }
      console.error('Error piping backend response:', error)
    })

    return new Response(readable, {
      headers: {
        'Content-Type': 'text/plain; charset=utf-8',
        'Cache-Control': 'no-cache, no-store, must-revalidate',
        'Connection': 'keep-alive',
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
