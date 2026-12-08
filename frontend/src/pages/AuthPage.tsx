import { useState, type FormEvent } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import { useAuth } from "../lib/auth";
import { Button } from "../components/Button";
import { Card } from "../components/Card";

export function AuthPage() {
  const [searchParams] = useSearchParams();
  const initialMode = searchParams.get("mode") === "register" ? "register" : "login";
  const [mode, setMode] = useState<"login" | "register">(initialMode);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const { user, login, register, logout, deleteAccount } = useAuth();
  const navigate = useNavigate();

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      if (mode === "login") {
        await login(email, password);
      } else {
        await register(email, password);
      }
      navigate("/cabinet");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Authentication failed.");
    } finally {
      setLoading(false);
    }
  };

  if (user) {
    return (
      <div className="mx-auto max-w-lg px-lg py-3xl">
        <Card variant="elevated" className="space-y-lg">
          <h1 className="font-display text-display-lg font-bold text-ink">
            Account settings
          </h1>
          <p className="text-body-md text-body">
            Signed in as <span className="font-medium text-ink">{user.email}</span>
          </p>
          <div className="flex flex-wrap gap-md">
            <Button variant="subtle" onClick={logout}>
              Log out
            </Button>
            <Button
              variant="primary"
              onClick={async () => {
                await deleteAccount();
                navigate("/");
              }}
            >
              Delete account & data
            </Button>
          </div>
        </Card>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-lg px-lg py-3xl">
      <Card variant="soft-tinted" className="space-y-xl">
        <div className="space-y-xs">
          <h1 className="font-display text-display-lg font-bold text-ink">
            {mode === "login" ? "Log in to MediLens" : "Create your account"}
          </h1>
          <p className="text-body-sm text-body">
            Save medicines to your personal cabinet and manage lookup history.
          </p>
        </div>

        <form onSubmit={handleSubmit} className="space-y-lg">
          <div className="space-y-xs">
            <label htmlFor="auth-email" className="text-body-sm-strong text-ink">
              Email address
            </label>
            <input
              id="auth-email"
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="you@example.com"
              className="w-full rounded-md bg-canvas px-lg py-lg text-body-md text-ink placeholder:text-mute"
            />
          </div>

          <div className="space-y-xs">
            <label htmlFor="auth-password" className="text-body-sm-strong text-ink">
              Password (minimum 8 characters)
            </label>
            <input
              id="auth-password"
              type="password"
              required
              minLength={8}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="••••••••"
              className="w-full rounded-md bg-canvas px-lg py-lg text-body-md text-ink placeholder:text-mute"
            />
          </div>

          {error && (
            <div role="alert" className="rounded-md bg-canvas p-md text-body-sm text-ink border border-ink">
              {error}
            </div>
          )}

          <Button type="submit" variant="primary" className="w-full" disabled={loading}>
            {loading
              ? "Please wait..."
              : mode === "login"
                ? "Log in"
                : "Create account"}
          </Button>
        </form>

        <div className="pt-md border-t border-surface-pressed text-body-sm text-body">
          {mode === "login" ? (
            <button
              type="button"
              onClick={() => {
                setMode("register");
                setError(null);
              }}
              className="font-medium text-ink underline underline-offset-4"
            >
              Need an account? Sign up
            </button>
          ) : (
            <button
              type="button"
              onClick={() => {
                setMode("login");
                setError(null);
              }}
              className="font-medium text-ink underline underline-offset-4"
            >
              Already have an account? Log in
            </button>
          )}
        </div>
      </Card>
    </div>
  );
}
