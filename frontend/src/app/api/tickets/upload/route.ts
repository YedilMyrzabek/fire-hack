import { NextRequest, NextResponse } from "next/server";

export async function POST(request: NextRequest) {
    const backendUrl = process.env.NEXT_PUBLIC_API_URL || "http://localhost:5039";
    
    try {
        const formData = await request.formData();
        
        const response = await fetch(`${backendUrl}/api/tickets/upload`, {
            method: "POST",
            body: formData,
        });

        if (!response.ok) {
            return NextResponse.json({ error: response.statusText }, { status: response.status });
        }
        
        const data = await response.json();
        return NextResponse.json(data);
    } catch (error) {
        console.error("Upload API Error:", error);
        return NextResponse.json({ error: "Internal Server Error" }, { status: 500 });
    }
}
