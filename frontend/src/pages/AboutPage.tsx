import { Card } from "../components/Card";
import { DisclaimerBanner } from "../components/DisclaimerBanner";

export function AboutPage() {
  return (
    <div className="mx-auto max-w-[1200px] px-lg py-3xl lg:px-3xl space-y-2xl">
      <div className="space-y-md">
        <h1 className="font-display text-display-xl font-bold text-ink">
          About MediLens & data sources
        </h1>
        <p className="text-body-lg text-body max-w-2xl">
          MediLens is an educational portfolio project for medicine identification and
          evidence-only label lookup. It is not a clinical tool.
        </p>
      </div>

      <DisclaimerBanner />

      <div className="grid grid-cols-1 gap-xl md:grid-cols-2">
        <Card variant="elevated" className="space-y-md">
          <h2 className="font-display text-display-md font-bold text-ink">
            Primary data source
          </h2>
          <p className="text-body-md text-body">
            Official structured product labels are sourced from the{" "}
            <a
              href="https://open.fda.gov/apis/drug/label/"
              target="_blank"
              rel="noreferrer"
              className="text-link underline"
            >
              openFDA Drug Label API
            </a>{" "}
            (US FDA public domain data). Every label section records the source name,
            source URL, and fetch timestamp.
          </p>
        </Card>

        <Card variant="elevated" className="space-y-md">
          <h2 className="font-display text-display-md font-bold text-ink">
            Non-negotiable safety rules
          </h2>
          <ul className="list-disc pl-xl space-y-xs text-body-md text-body">
            <li>No dosing instructions, schedules, or treatment advice.</li>
            <li>No "safe to combine" claims—only cited label evidence.</li>
            <li>Every photo or voice scan requires explicit user confirmation.</li>
            <li>Uploaded photos are processed in memory and never stored.</li>
          </ul>
        </Card>
      </div>
    </div>
  );
}
