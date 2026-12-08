import { Link } from "react-router-dom";

export function Footer() {
  return (
    <footer className="bg-primary text-on-dark px-lg py-3xl lg:px-3xl">
      <div className="mx-auto max-w-[1200px] space-y-2xl">
        <div className="grid grid-cols-1 gap-2xl md:grid-cols-3">
          <div className="space-y-sm">
            <p className="font-display text-display-sm font-bold text-on-dark">MediLens</p>
            <p className="text-body-sm text-mute">
              Educational medicine identification and evidence-only label interaction checker.
            </p>
          </div>

          <div className="space-y-sm">
            <p className="text-body-md-strong text-on-dark">Explore</p>
            <ul className="space-y-xs text-body-sm text-mute">
              <li>
                <Link to="/" className="hover:text-on-dark">
                  Identify a medicine
                </Link>
              </li>
              <li>
                <Link to="/interactions" className="hover:text-on-dark">
                  Interaction checker
                </Link>
              </li>
              <li>
                <Link to="/cabinet" className="hover:text-on-dark">
                  Medicine cabinet
                </Link>
              </li>
              <li>
                <Link to="/about" className="hover:text-on-dark">
                  Data sources & safety rules
                </Link>
              </li>
            </ul>
          </div>

          <div className="space-y-sm">
            <p className="text-body-md-strong text-on-dark">Safety notice</p>
            <p className="text-body-sm text-mute">
              Educational information only. Not medical advice. Consult a doctor or pharmacist.
            </p>
            <p className="text-caption text-mute">
              Primary label data: openFDA Drug Label API (public domain US FDA data).
            </p>
          </div>
        </div>

        <div className="border-t border-black-elevated pt-lg flex flex-col sm:flex-row items-start sm:items-center justify-between gap-md text-caption text-mute">
          <span>MediLens — Educational Portfolio Project</span>
          <span>No dosing advice · No unverified claims · Source-cited only</span>
        </div>
      </div>
    </footer>
  );
}
