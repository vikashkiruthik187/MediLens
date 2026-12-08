import { useState, type FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  Camera,
  ChevronDown,
  Mic,
  Search,
  Upload,
  ArrowRight,
  Pill,
} from "lucide-react";
import { api, type DrugSearchItem } from "../lib/api";
import { Button } from "../components/Button";
import { CameraCaptureModal } from "../components/CameraCaptureModal";
import { Card } from "../components/Card";
import { ConfidenceBadge } from "../components/ConfidenceBadge";
import { DisclaimerBanner } from "../components/DisclaimerBanner";
import {
  InteractionEvidenceIllustration,
  MedicineScanIllustration,
} from "../components/Illustrations";

type InputMode = "search" | "photo" | "voice";

const QUICK_CATEGORIES = [
  "Acetaminophen",
  "Ibuprofen",
  "Metformin",
  "Lisinopril",
  "Warfarin",
  "Omeprazole",
];

const FAQS = [
  {
    q: "Where does MediLens get its medicine label information?",
    a: "All label sections (indications, warnings, contraindications, adverse reactions, and drug interactions) are ingested from the official openFDA Drug Label API and stored with the source link and fetch date.",
  },
  {
    q: "Why does MediLens ask me to confirm a photo or voice match?",
    a: "OCR and speech recognition can misread packaging or sound-alike names. MediLens never accepts a scanned or spoken match automatically—you always confirm the right medicine first.",
  },
  {
    q: "What does 'No interaction found in the sources checked' mean?",
    a: "It means no matching sentence was found in the cited label sections we checked. It does not mean a combination is safe. Always ask a pharmacist or doctor.",
  },
  {
    q: "Are my uploaded medicine photos saved?",
    a: "No. Uploaded images are processed strictly in memory to extract text and are never written to disk or stored in logs.",
  },
];

interface SpeechRecognitionEventLike {
  results: { [index: number]: { [index: number]: { transcript: string } } };
}

interface SpeechRecognitionLike {
  lang: string;
  interimResults: boolean;
  maxAlternatives: number;
  onresult: ((event: SpeechRecognitionEventLike) => void) | null;
  onerror: ((event: { error: string }) => void) | null;
  onend: (() => void) | null;
  start: () => void;
}

export function HomePage() {
  const navigate = useNavigate();
  const [mode, setMode] = useState<InputMode>("search");
  const [query, setQuery] = useState("");
  const [results, setResults] = useState<DrugSearchItem[] | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [cameraOpen, setCameraOpen] = useState(false);
  const [listening, setListening] = useState(false);
  const [openFaq, setOpenFaq] = useState<number | null>(0);

  const runTextSearch = async (searchTerm: string) => {
    const trimmed = searchTerm.trim();
    if (!trimmed) return;
    setLoading(true);
    setError(null);
    try {
      const res = await api.searchDrugs(trimmed);
      setResults(res.results);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Search failed.");
    } finally {
      setLoading(false);
    }
  };

  const handleSearchSubmit = async (e: FormEvent) => {
    e.preventDefault();
    await runTextSearch(query);
  };

  const handleImageBlob = async (file: File | Blob, filename: string) => {
    setCameraOpen(false);
    setLoading(true);
    setError(null);
    try {
      const scanRes = await api.scanImage(file, filename);
      navigate("/confirm", { state: { scan: scanRes } });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not process image.");
    } finally {
      setLoading(false);
    }
  };

  const handleVoiceCapture = () => {
    const win = window as unknown as {
      SpeechRecognition?: new () => SpeechRecognitionLike;
      webkitSpeechRecognition?: new () => SpeechRecognitionLike;
    };
    const SpeechRec = win.SpeechRecognition || win.webkitSpeechRecognition;
    if (!SpeechRec) {
      setError(
        "Voice recognition is not supported in this browser. Please type the medicine name instead."
      );
      return;
    }
    setError(null);
    setListening(true);
    const recognition = new SpeechRec();
    recognition.lang = "en-US";
    recognition.interimResults = false;
    recognition.maxAlternatives = 1;

    recognition.onresult = async (event) => {
      const transcript = event.results[0]?.[0]?.transcript || "";
      setListening(false);
      if (!transcript) return;
      setLoading(true);
      try {
        const scanRes = await api.scanVoice(transcript);
        navigate("/confirm", { state: { scan: scanRes } });
      } catch (err) {
        setError(err instanceof Error ? err.message : "Voice matching failed.");
      } finally {
        setLoading(false);
      }
    };

    recognition.onerror = (ev) => {
      setListening(false);
      if (ev.error === "not-allowed") {
        setError(
          "Microphone permission was denied. Allow microphone access or type the medicine name."
        );
      } else {
        setError("Could not capture speech. Please try again or type the medicine name.");
      }
    };

    recognition.onend = () => setListening(false);
    recognition.start();
  };

  return (
    <div>
      {/* Hero Band Light */}
      <section className="bg-canvas px-lg py-3xl lg:px-3xl">
        <div className="mx-auto grid max-w-[1200px] grid-cols-1 items-center gap-3xl lg:grid-cols-12">
          <div className="lg:col-span-6 space-y-xl">
            <h1 className="font-display text-display-xl md:text-display-xxl font-bold text-ink">
              Identify any medicine, clearly.
            </h1>
            <p className="text-body-lg text-body max-w-xl">
              Look up official label sections with cited sources, scan a medicine box or
              strip, or check two or more medicines for documented interactions.
            </p>
            <DisclaimerBanner />
          </div>

          <div className="lg:col-span-6">
            <div className="rounded-xl bg-canvas p-lg md:p-2xl shadow-level-2 border border-canvas-soft space-y-lg">
              {/* Tab Toggle: rounded-pill-tab 36px */}
              <div
                role="tablist"
                aria-label="Identification input method"
                className="inline-flex rounded-pill-tab bg-canvas-soft p-xxs gap-xxs"
              >
                <button
                  type="button"
                  role="tab"
                  aria-selected={mode === "search"}
                  onClick={() => {
                    setMode("search");
                    setError(null);
                  }}
                  className={`min-h-[44px] inline-flex items-center gap-xs rounded-pill-tab px-lg text-body-sm-strong transition-colors ${
                    mode === "search"
                      ? "bg-primary text-on-primary"
                      : "text-ink hover:bg-surface-pressed"
                  }`}
                >
                  <Search className="h-4 w-4" />
                  <span>Type</span>
                </button>
                <button
                  type="button"
                  role="tab"
                  aria-selected={mode === "photo"}
                  onClick={() => {
                    setMode("photo");
                    setError(null);
                  }}
                  className={`min-h-[44px] inline-flex items-center gap-xs rounded-pill-tab px-lg text-body-sm-strong transition-colors ${
                    mode === "photo"
                      ? "bg-primary text-on-primary"
                      : "text-ink hover:bg-surface-pressed"
                  }`}
                >
                  <Camera className="h-4 w-4" />
                  <span>Photo</span>
                </button>
                <button
                  type="button"
                  role="tab"
                  aria-selected={mode === "voice"}
                  onClick={() => {
                    setMode("voice");
                    setError(null);
                  }}
                  className={`min-h-[44px] inline-flex items-center gap-xs rounded-pill-tab px-lg text-body-sm-strong transition-colors ${
                    mode === "voice"
                      ? "bg-primary text-on-primary"
                      : "text-ink hover:bg-surface-pressed"
                  }`}
                >
                  <Mic className="h-4 w-4" />
                  <span>Voice</span>
                </button>
              </div>

              {mode === "search" && (
                <form onSubmit={handleSearchSubmit} className="space-y-md">
                  <label htmlFor="medicine-search" className="sr-only">
                    Medicine brand or generic name
                  </label>
                  <div className="flex items-center gap-md rounded-md bg-canvas-soft px-lg py-md">
                    <Search className="h-5 w-5 text-body shrink-0" aria-hidden="true" />
                    <input
                      id="medicine-search"
                      type="text"
                      value={query}
                      onChange={(e) => setQuery(e.target.value)}
                      placeholder="Enter generic or brand name (e.g. Ibuprofen)"
                      className="w-full bg-transparent text-body-md text-ink placeholder:text-mute focus:outline-none"
                    />
                  </div>
                  <Button
                    type="submit"
                    variant="primary"
                    className="w-full"
                    disabled={loading || !query.trim()}
                  >
                    {loading ? "Searching..." : "Search label"}
                  </Button>
                </form>
              )}

              {mode === "photo" && (
                <div className="space-y-md">
                  <p className="text-body-sm text-body">
                    Photograph a medicine box or blister strip. Images are processed in
                    memory and never saved.
                  </p>
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-md">
                    <Button variant="primary" onClick={() => setCameraOpen(true)}>
                      <Camera className="h-4 w-4" />
                      <span>Use live camera</span>
                    </Button>
                    <label className="inline-flex min-h-[44px] cursor-pointer items-center justify-center gap-sm rounded-pill bg-canvas-soft px-lg py-md text-button-md text-ink hover:bg-surface-pressed">
                      <Upload className="h-4 w-4" />
                      <span>Upload photo</span>
                      <input
                        type="file"
                        accept="image/jpeg,image/png,image/webp"
                        className="sr-only"
                        onChange={(e) => {
                          const f = e.target.files?.[0];
                          if (f) handleImageBlob(f, f.name);
                        }}
                      />
                    </label>
                  </div>
                </div>
              )}

              {mode === "voice" && (
                <div className="space-y-md">
                  <p className="text-body-sm text-body">
                    Speak a medicine name clearly. Phonetic matching helps catch
                    sound-alike spellings, and you will always confirm the match.
                  </p>
                  <Button
                    variant="primary"
                    className="w-full"
                    onClick={handleVoiceCapture}
                    disabled={listening || loading}
                  >
                    <Mic className="h-4 w-4" />
                    <span>{listening ? "Listening..." : "Start voice capture"}</span>
                  </Button>
                </div>
              )}

              {error && (
                <div
                  role="alert"
                  className="rounded-md bg-canvas-soft p-md text-body-sm text-ink border border-ink"
                >
                  {error}
                </div>
              )}
            </div>
          </div>
        </div>
      </section>

      {/* Search Results */}
      {results !== null && (
        <section className="mx-auto max-w-[1200px] px-lg pb-3xl lg:px-3xl space-y-lg">
          <div className="flex items-center justify-between">
            <h2 className="font-display text-display-md font-bold text-ink">
              Matches for "{query}"
            </h2>
            <Button variant="subtle" onClick={() => setResults(null)}>
              Clear
            </Button>
          </div>

          {results.length === 0 ? (
            <Card variant="soft-tinted">
              <p className="text-body-md text-ink font-medium">
                We could not identify this medicine in the current label database.
              </p>
              <p className="text-body-sm text-body mt-xs">
                Try checking the spelling or searching by the active generic ingredient.
              </p>
            </Card>
          ) : (
            <div className="grid grid-cols-1 gap-lg md:grid-cols-2">
              {results.map((item) => (
                <Card key={item.drug.id} variant="elevated" className="flex flex-col justify-between gap-lg">
                  <div className="space-y-sm">
                    <div className="flex items-start justify-between gap-md">
                      <div>
                        <h3 className="font-display text-display-sm font-bold text-ink">
                          {item.drug.generic_name}
                        </h3>
                        {item.drug.brand_names.length > 0 && (
                          <p className="text-body-sm text-body mt-xxs">
                            Brands: {item.drug.brand_names.join(", ")}
                          </p>
                        )}
                      </div>
                      <ConfidenceBadge confidence={item.confidence} />
                    </div>
                  </div>
                  <div className="flex items-center justify-between pt-md border-t border-canvas-soft">
                    <span className="text-caption text-body">
                      Matched on: {item.matched_on}
                    </span>
                    <Link
                      to={`/drugs/${item.drug.id}`}
                      className="inline-flex min-h-[44px] items-center gap-xs rounded-pill bg-primary px-lg py-sm text-button-md text-on-primary hover:bg-black-elevated"
                    >
                      <span>View label</span>
                      <ArrowRight className="h-4 w-4" />
                    </Link>
                  </div>
                </Card>
              ))}
            </div>
          )}
        </section>
      )}

      {/* Category Chips */}
      <section className="mx-auto max-w-[1200px] px-lg pb-3xl lg:px-3xl space-y-lg">
        <h2 className="font-display text-display-md font-bold text-ink">
          Commonly checked medicines
        </h2>
        <div className="flex flex-wrap gap-md">
          {QUICK_CATEGORIES.map((name) => (
            <button
              key={name}
              type="button"
              onClick={() => {
                setMode("search");
                setQuery(name);
                runTextSearch(name);
              }}
              className="inline-flex min-h-[44px] items-center gap-sm rounded-pill bg-canvas-soft px-lg py-sm text-body-sm-strong text-ink hover:bg-surface-pressed"
            >
              <Pill className="h-4 w-4" aria-hidden="true" />
              <span>{name}</span>
            </button>
          ))}
        </div>
      </section>

      {/* Promo Card Illustrated (2-column white card) */}
      <section className="mx-auto max-w-[1200px] px-lg pb-3xl lg:px-3xl">
        <Card variant="elevated" className="grid grid-cols-1 items-center gap-2xl md:grid-cols-2">
          <MedicineScanIllustration />
          <div className="space-y-lg">
            <h2 className="font-display text-display-lg font-bold text-ink">
              Official label sections, never guessed
            </h2>
            <p className="text-body-md text-body">
              Every indication, warning, contraindication, and interaction passage comes
              directly from stored openFDA labels with a source link and fetch date.
            </p>
            <div className="flex flex-wrap gap-md">
              <Button variant="subtle" onClick={() => setCameraOpen(true)}>
                Try camera scan
              </Button>
              <Link
                to="/about"
                className="inline-flex min-h-[44px] items-center justify-center rounded-pill bg-primary px-xl py-md text-button-md text-on-primary hover:bg-black-elevated"
              >
                Read data sources
              </Link>
            </div>
          </div>
        </Card>
      </section>

      {/* Polarity-Flipped Dark Promo Band */}
      <section className="bg-ink text-on-dark px-lg py-3xl lg:px-3xl">
        <div className="mx-auto grid max-w-[1200px] grid-cols-1 items-center gap-2xl md:grid-cols-2">
          <div className="space-y-lg">
            <h2 className="font-display text-display-xl font-bold text-on-dark">
              Check two or more medicines for cited interactions
            </h2>
            <p className="text-body-md text-mute">
              MediLens searches official drug interaction sections across your selected
              medicines and quotes the exact label evidence. If nothing is found, we tell
              you plainly—and never claim a combination is safe.
            </p>
            <Link
              to="/interactions"
              className="inline-flex min-h-[44px] items-center justify-center gap-sm rounded-pill bg-canvas px-xl py-md text-button-md text-ink hover:bg-surface-pressed"
            >
              <span>Open interaction checker</span>
              <ArrowRight className="h-4 w-4" />
            </Link>
          </div>
          <InteractionEvidenceIllustration />
        </div>
      </section>

      {/* FAQ Accordion */}
      <section className="mx-auto max-w-[1200px] px-lg py-3xl lg:px-3xl space-y-xl">
        <h2 className="font-display text-display-lg font-bold text-ink">
          Frequently asked questions
        </h2>
        <div className="divide-y divide-surface-pressed border-t border-b border-surface-pressed">
          {FAQS.map((item, idx) => {
            const expanded = openFaq === idx;
            return (
              <div key={item.q} className="py-lg">
                <button
                  type="button"
                  aria-expanded={expanded}
                  onClick={() => setOpenFaq(expanded ? null : idx)}
                  className="flex w-full min-h-[44px] items-center justify-between gap-md text-left text-body-md-strong text-ink"
                >
                  <span>{item.q}</span>
                  <ChevronDown
                    className={`h-5 w-5 shrink-0 transition-transform ${
                      expanded ? "rotate-180" : ""
                    }`}
                  />
                </button>
                {expanded && <p className="mt-sm text-body-md text-body">{item.a}</p>}
              </div>
            );
          })}
        </div>
      </section>

      <CameraCaptureModal
        open={cameraOpen}
        onClose={() => setCameraOpen(false)}
        onCaptureBlob={handleImageBlob}
      />
    </div>
  );
}
