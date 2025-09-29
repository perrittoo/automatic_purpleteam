import { NextRequest, NextResponse } from 'next/server';

export async function POST(request: NextRequest) {
  try {
    const { tags, atomic_ordering } = await request.json();

    if (!tags || !Array.isArray(tags)) {
      return NextResponse.json(
        { error: 'Invalid tags data' },
        { status: 400 }
      );
    }

    // Gọi đến backend để tạo và tải file
    const backendUrl = process.env.BACKEND_URL || 'http://127.0.0.1:5000';
    
    const response = await fetch(`${backendUrl}/download_profile`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({ 
        atomic_ordering: atomic_ordering,
      }),
    });

    if (!response.ok) {
      throw new Error(`Backend error: ${response.status}`);
    }

    // Lấy file từ backend
    const fileBuffer = await response.arrayBuffer();
    
    // Tạo response với file từ backend
    return new NextResponse(fileBuffer, {
      status: 200,
      headers: {
        'Content-Type': 'application/json',
        'Content-Disposition': `attachment; filename="adversary-profile-${new Date().toISOString().split('T')[0]}.json"`,
      },
    });
  } catch (error) {
    console.error('Error downloading profile file:', error);
    return NextResponse.json(
      { error: 'Failed to download profile file. Please try again.' },
      { status: 500 }
    );
  }
}
