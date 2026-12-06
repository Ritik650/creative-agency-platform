"use client";

import { useState, useEffect, Suspense } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { loginAction, type LoginResult } from "@/actions/auth";
import { useAuth } from "@/lib/auth";
import { Alert, AlertDescription } from "@/components/ui/alert";

const users = [
  { id: "usr_001", email: "owner@agency.com", name: "Rajesh Menon", role: "agency_owner" },
  { id: "usr_002", email: "ops@agency.com", name: "Ananya Gupta", role: "ops_admin" },
  { id: "usr_003", email: "pm@agency.com", name: "Vikram Patel", role: "project_manager" },
  { id: "usr_004", email: "pm2@agency.com", name: "Priya Nair", role: "project_manager" },
  { id: "usr_005", email: "team@agency.com", name: "Arjun Reddy", role: "team_member" },
  { id: "usr_006", email: "dev@agency.com", name: "Karthik Iyer", role: "team_member" },
  { id: "usr_007", email: "copy@agency.com", name: "Neha Sharma", role: "team_member" },
  { id: "usr_008", email: "anim@agency.com", name: "Sneha Joshi", role: "team_member" },
  { id: "usr_009", email: "client@agency.com", name: "Rohan Kapoor", role: "client" },
  { id: "usr_010", email: "client2@agency.com", name: "Meera Desai", role: "client" },
  { id: "usr_011", email: "riya@agency.com", name: "Riya Malhotra", role: "team_member" },
  { id: "usr_012", email: "vikram.s@agency.com", name: "Vikram Singh", role: "team_member" },
  { id: "usr_013", email: "amit@agency.com", name: "Amit Joshi", role: "team_member" },
  { id: "usr_014", email: "isha@agency.com", name: "Ishaan Verma", role: "team_member" },
  { id: "usr_015", email: "deepa@agency.com", name: "Deepa Krishnan", role: "team_member" },
  { id: "usr_016", email: "rohan.t@agency.com", name: "Rohan Thakur", role: "team_member" },
  { id: "usr_017", email: "client3@agency.com", name: "Kavita Rao", role: "client" },
] as const;
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Button } from "@/components/ui/button";
import { Separator } from "@/components/ui/separator";

/**
 * Sign-in page component.
 * Uses the loginAction server action for authentication.
 */
export default function SignInPage() {
  return (
    <Suspense
      fallback={
        <div className="flex min-h-screen items-center justify-center">
          <p className="text-muted-foreground">Loading...</p>
        </div>
      }
    >
      <SignInForm />
    </Suspense>
  );
}

function SignInForm() {
  const { user, isLoading, refreshUser } = useAuth();
  const router = useRouter();
  const searchParams = useSearchParams();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [isPending, setIsPending] = useState(false);
  const [error, setError] = useState("");

  // Get redirect URL from query params
  const redirectUrl = searchParams.get("redirect") || "/";

  // Redirect if already authenticated
  useEffect(() => {
    if (!isLoading && user) {
      router.push(redirectUrl);
    }
  }, [user, isLoading, router, redirectUrl]);

  /**
   * Handle form submission using the login server action.
   */
  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setIsPending(true);
    setError("");

    const formData = new FormData();
    formData.append("email", email);
    formData.append("password", password);

    try {
      const result: LoginResult = await loginAction(formData);

      if (result.success) {
        // Refresh the user state in AuthProvider before navigating
        await refreshUser();
        // Redirect to the intended page or dashboard
        router.push(redirectUrl);
        router.refresh();
      } else {
        // Show error message
        setError(result.error || "Invalid email or password.");
      }
    } catch (error) {
      console.error("Login error:", error);
      setError("An unexpected error occurred. Please try again.");
    } finally {
      setIsPending(false);
    }
  };

  /**
   * Quick login for development/demo purposes.
   * Pre-fills the form and submits.
   */
  const handleQuickLogin = async (userEmail: string) => {
    setEmail(userEmail);
    setPassword("123456");
    setIsPending(true);
    setError("");

    const formData = new FormData();
    formData.append("email", userEmail);
    formData.append("password", "123456");

    try {
      const result: LoginResult = await loginAction(formData);

      if (result.success) {
        // Refresh the user state in AuthProvider before navigating
        await refreshUser();
        router.push(redirectUrl);
        router.refresh();
      } else {
        setError(result.error || "Invalid email or password.");
      }
    } catch (error) {
      console.error("Quick login error:", error);
      setError("An unexpected error occurred. Please try again.");
    } finally {
      setIsPending(false);
    }
  };

  // Show loading state while checking authentication
  if (isLoading) {
    return (
      <div className="flex min-h-screen items-center justify-center">
        <p className="text-muted-foreground">Loading...</p>
      </div>
    );
  }

  // Don't render the form if already authenticated
  if (user) {
    return (
      <div className="flex min-h-screen items-center justify-center">
        <p className="text-muted-foreground">Redirecting...</p>
      </div>
    );
  }

  return (
    <div className="flex min-h-screen items-center justify-center bg-background p-4">
      <Card className="w-full max-w-md">
        <CardHeader>
          <CardTitle className="text-2xl">Sign In</CardTitle>
          <CardDescription>
            Sign in to your account to continue.
          </CardDescription>
        </CardHeader>
        <CardContent className="flex flex-col gap-6">
          {error && (
            <Alert variant="destructive" role="alert">
              <AlertDescription>{error}</AlertDescription>
            </Alert>
          )}
          <form onSubmit={handleSubmit} className="flex flex-col gap-4">
            <div className="flex flex-col gap-2">
              <Label htmlFor="email">Email</Label>
              <Input
                id="email"
                name="email"
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="you@example.com"
                disabled={isPending}
              />
            </div>

            <div className="flex flex-col gap-2">
              <Label htmlFor="password">Password</Label>
              <Input
                id="password"
                name="password"
                type="password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="Enter your password"
                disabled={isPending}
              />
            </div>

            <Button type="submit" className="w-full" disabled={isPending}>
              {isPending ? "Signing in..." : "Sign In"}
            </Button>
          </form>

          <div className="flex items-center gap-2">
            <Separator className="flex-1" />
            <span className="text-xs text-muted-foreground">Quick Login</span>
            <Separator className="flex-1" />
          </div>

          <div className="flex flex-col gap-2">
            {users.map((u) => {
              const roleLabel = u.role
                .split("_")
                .map((w) => w.charAt(0).toUpperCase() + w.slice(1))
                .join(" ");
              return (
                <Button
                  key={u.id}
                  variant="outline"
                  className="w-full justify-between"
                  onClick={() => handleQuickLogin(u.email)}
                  disabled={isPending}
                >
                  <span>{u.name}</span>
                  <span className="text-xs text-muted-foreground">
                    {u.email}
                  </span>
                </Button>
              );
            })}
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
