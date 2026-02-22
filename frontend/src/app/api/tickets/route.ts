import { NextRequest, NextResponse } from "next/server";

export async function GET(request: NextRequest) {
    const backendUrl = process.env.NEXT_PUBLIC_API_URL || "http://localhost:5039";
    
    try {
        const { searchParams } = new URL(request.url);
        
        const response = await fetch(`${backendUrl}/api/tickets?${searchParams.toString()}`);
        
        if (!response.ok) {
            return NextResponse.json({ error: response.statusText }, { status: response.status });
        }
        
        const data = await response.json();
        return NextResponse.json(data);
    } catch (error) {
        console.error("Get Tickets API Error:", error);
        return NextResponse.json({ error: "Internal Server Error" }, { status: 500 });
    }
}
