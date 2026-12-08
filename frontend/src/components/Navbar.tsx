import { useState } from "react";
import { Link, useLocation } from "react-router-dom";
import { Menu, X } from "lucide-react";
import { useAuth } from "../lib/auth";
import { Button } from "./Button";

const NAV_LINKS = [
  { to: "/", label: "Identify" },
  { to: "/interactions", label: "Interactions" },
  { to: "/cabinet", label: "Cabinet" },
  { to: "/history", label: "History" },
  { to: "/about", label: "About & Sources" },
];

export function Navbar() {
  const [open, setOpen] = useState(false);
  const { user, logout } = useAuth();
  const location = useLocation();

  return (
    <header className="sticky top-0 z-40 bg-canvas border-b border-canvas-soft">
      <nav
        aria-label="Primary navigation"
        className="mx-auto flex max-w-[1200px] items-center justify-between px-lg py-lg lg:px-3xl"
      >
        <div className="flex items-center gap-3xl">
          <Link
            to="/"
            className="font-display text-display-sm font-bold text-ink tracking-normal"
          >
            MediLens
          </Link>

          <div className="hidden lg:flex items-center gap-xl">
            {NAV_LINKS.map((item) => {
              const active = location.pathname === item.to;
              return (
                <Link
                  key={item.to}
                  to={item.to}
                  className={`text-body-md-strong transition-colors ${
                    active ? "text-ink underline underline-offset-8" : "text-body hover:text-ink"
                  }`}
                >
                  {item.label}
                </Link>
              );
            })}
          </div>
        </div>

        <div className="hidden lg:flex items-center gap-md">
          {user ? (
            <>
              <span className="text-body-sm text-body">{user.email}</span>
              <Button variant="subtle" onClick={logout}>
                Log out
              </Button>
            </>
          ) : (
            <>
              <Link
                to="/auth?mode=login"
                className="inline-flex min-h-[44px] items-center justify-center rounded-pill bg-canvas-soft px-lg py-md text-button-md text-ink hover:bg-surface-pressed"
              >
                Log in
              </Link>
              <Link
                to="/auth?mode=register"
                className="inline-flex min-h-[44px] items-center justify-center rounded-pill bg-primary px-xl py-md text-button-md text-on-primary hover:bg-black-elevated"
              >
                Sign up
              </Link>
            </>
          )}
        </div>

        <button
          type="button"
          aria-label={open ? "Close navigation menu" : "Open navigation menu"}
          aria-expanded={open}
          onClick={() => setOpen((v) => !v)}
          className="inline-flex h-11 w-11 items-center justify-center rounded-full bg-canvas-soft text-ink lg:hidden"
        >
          {open ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
        </button>
      </nav>

      {open && (
        <div className="border-t border-canvas-soft bg-canvas px-lg py-xl lg:hidden">
          <div className="flex flex-col gap-md">
            {NAV_LINKS.map((item) => (
              <Link
                key={item.to}
                to={item.to}
                onClick={() => setOpen(false)}
                className="min-h-[44px] flex items-center text-body-lg text-ink"
              >
                {item.label}
              </Link>
            ))}
            <div className="pt-md border-t border-canvas-soft flex flex-col gap-md">
              {user ? (
                <Button
                  variant="subtle"
                  onClick={() => {
                    logout();
                    setOpen(false);
                  }}
                >
                  Log out ({user.email})
                </Button>
              ) : (
                <>
                  <Link
                    to="/auth?mode=login"
                    onClick={() => setOpen(false)}
                    className="inline-flex min-h-[44px] items-center justify-center rounded-pill bg-canvas-soft px-lg py-md text-button-md text-ink"
                  >
                    Log in
                  </Link>
                  <Link
                    to="/auth?mode=register"
                    onClick={() => setOpen(false)}
                    className="inline-flex min-h-[44px] items-center justify-center rounded-pill bg-primary px-lg py-md text-button-md text-on-primary"
                  >
                    Sign up
                  </Link>
                </>
              )}
            </div>
          </div>
        </div>
      )}
    </header>
  );
}
