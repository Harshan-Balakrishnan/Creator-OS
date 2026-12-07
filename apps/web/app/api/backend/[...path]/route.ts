import { NextRequest, NextResponse } from "next/server";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

type RouteContext = {
  params: Promise<{ path: string[] }>;
};

const API_ORIGIN = process.env.CREATOR_OS_API_ORIGIN?.trim().replace(/\/+$/, "");

async function proxy(request: NextRequest, context: RouteContext): Promise<NextResponse> {
  if (!API_ORIGIN) {
    return NextResponse.json(
      {
        detail:
          "The Creator OS backend is not connected to this preview yet. Your information has not been stored. Please try again after the secure API and database are configured.",
      },
      { status: 503, headers: { "Cache-Control": "no-store" } },
    );
  }

  const { path } = await context.params;
  const upstreamPath = "/" + path.map((segment) => encodeURIComponent(segment)).join("/");
  const upstreamUrl = new URL(upstreamPath, API_ORIGIN + "/");
  upstreamUrl.search = request.nextUrl.search;

  const headers = new Headers();
  for (const name of ["accept", "content-type", "cookie", "origin", "user-agent", "x-csrf-token"]) {
    const value = request.headers.get(name);
    if (value) headers.set(name, value);
  }

  const method = request.method.toUpperCase();
  const body = method === "GET" || method === "HEAD" ? undefined : await request.arrayBuffer();

  let upstream: Response;
  try {
    upstream = await fetch(upstreamUrl, {
      method,
      headers,
      body,
      cache: "no-store",
      redirect: "manual",
    });
  } catch {
    return NextResponse.json(
      { detail: "The Creator OS API could not be reached. Please try again shortly." },
      { status: 502, headers: { "Cache-Control": "no-store" } },
    );
  }

  const response = new NextResponse(upstream.body, {
    status: upstream.status,
    headers: {
      "Cache-Control": "no-store",
      "Content-Type": upstream.headers.get("content-type") ?? "application/json",
    },
  });

  for (const cookie of upstream.headers.getSetCookie()) {
    const firstPartyCookie = cookie
      .replace(/;\s*Path=\/api\/v1(?=;|$)/i, "; Path=/api/backend/api/v1")
      .replace(/;\s*Path=\/(?=;|$)/i, "; Path=/api/backend");
    response.headers.append("Set-Cookie", firstPartyCookie);
  }

  return response;
}

export const GET = proxy;
export const POST = proxy;
export const PUT = proxy;
export const PATCH = proxy;
export const DELETE = proxy;
export const OPTIONS = proxy;
