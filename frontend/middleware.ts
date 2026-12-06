import { NextRequest, NextResponse } from "next/server";

/**
 * Next.js middleware for route protection.
 * Checks authentication for protected routes and redirects to login if needed.
 */

/**
 * Routes that don't require authentication.
 * - /auth/* - Authentication pages (login, etc.)
 * - /api/* - API routes
 * - /_next/* - Next.js internal routes
 * - Static files (favicon, images, etc.)
 */
const PUBLIC_ROUTES = [
  "/auth",
  "/api",
  "/_next",
];

/**
 * Static file extensions that should be publicly accessible.
 */
const STATIC_EXTENSIONS = [
  ".ico",
  ".png",
  ".jpg",
  ".jpeg",
  ".gif",
  ".svg",
  ".webp",
  ".css",
  ".js",
  ".woff",
  ".woff2",
  ".ttf",
  ".eot",
];

/**
 * Check if a path is a public route.
 */
function isPublicRoute(pathname: string): boolean {
  // Check if path starts with any public route prefix
  if (PUBLIC_ROUTES.some((route) => pathname.startsWith(route))) {
    return true;
  }

  // Check if path is a static file
  if (STATIC_EXTENSIONS.some((ext) => pathname.endsWith(ext))) {
    return true;
  }

  // Root path is public (redirects to dashboard if authenticated)
  if (pathname === "/") {
    return true;
  }

  return false;
}

/**
 * Check if the path is a protected app route.
 * Protected routes are under /(app) route group.
 */
function isProtectedRoute(pathname: string): boolean {
  // The (app) route group contains protected pages
  // These paths include: /projects, /tasks, /milestones, /budgets, /team, /settings, /notifications
  const protectedPrefixes = [
    "/projects",
    "/tasks",
    "/milestones",
    "/budgets",
    "/team",
    "/settings",
    "/notifications",
  ];

  return protectedPrefixes.some((prefix) => pathname.startsWith(prefix));
}

export function middleware(request: NextRequest) {
  const { pathname } = request.nextUrl;

  // Allow public routes (except root - root should redirect to dashboard or login)
  if (isPublicRoute(pathname) && pathname !== "/") {
    return NextResponse.next();
  }

  // Handle root path - show dashboard if authenticated, otherwise redirect to login
  if (pathname === "/") {
    const token = request.cookies.get("access_token");
    if (token) {
      // Authenticated user - show dashboard
      return NextResponse.next();
    }
    // Not authenticated - redirect to login
    return NextResponse.redirect(new URL("/auth/signin", request.url));
  }

  // Check authentication for protected routes
  if (isProtectedRoute(pathname)) {
    const token = request.cookies.get("access_token");

    // If no token, redirect to login
    if (!token) {
      const loginUrl = new URL("/auth/signin", request.url);
      // Add the original URL as a redirect parameter
      loginUrl.searchParams.set("redirect", pathname);
      return NextResponse.redirect(loginUrl);
    }

    // User is authenticated, continue
    return NextResponse.next();
  }

  // For any other routes, allow through
  return NextResponse.next();
}

/**
 * Configure which routes the middleware should run on.
 */
export const config = {
  matcher: [
    /*
     * Match all request paths except:
     * - _next/static (static files)
     * - _next/image (image optimization files)
     * - favicon.ico (favicon file)
     * - public folder files
     */
    "/((?!_next/static|_next/image|favicon.ico|public/).*)",
  ],
};
