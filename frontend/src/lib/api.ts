export interface DrugSummary {
  id: number;
  generic_name: string;
  brand_names: string[];
  source: string;
  source_id: string;
}

export interface DrugSearchItem {
  drug: DrugSummary;
  confidence: number;
  matched_on: string;
}

export interface DrugSearchResponse {
  query: string;
  results: DrugSearchItem[];
  disclaimer: string;
}

export interface LabelSection {
  id: number;
  section_type: string;
  text: string;
  source_name: string;
  source_url: string;
  fetched_at: string;
}

export interface DrugLabelResponse {
  drug: DrugSummary;
  sections: LabelSection[];
  disclaimer: string;
}

export interface ScanCandidate {
  drug: DrugSummary;
  confidence: number;
  matched_on: string;
}

export interface ScanResponse {
  input_type: "image" | "voice";
  extracted_text: string;
  identified: boolean;
  message: string;
  candidates: ScanCandidate[];
  disclaimer: string;
}

export interface EvidenceSnippet {
  quote: string;
  section: string;
  source_name: string;
  source_url: string;
  fetched_at: string | null;
}

export interface PairInteraction {
  drug_a_id: number;
  drug_a_name: string;
  drug_b_id: number;
  drug_b_name: string;
  found: boolean;
  message: string;
  evidence: EvidenceSnippet[];
}

export interface InteractionCheckResponse {
  pairs: PairInteraction[];
  disclaimer: string;
}

export interface CabinetItem {
  id: number;
  drug: DrugSummary;
  note: string;
  added_at: string;
}

export interface HistoryItem {
  id: number;
  input_type: "text" | "voice" | "image";
  raw_input: string;
  matched_drug: DrugSummary | null;
  confidence: number;
  created_at: string;
}

export interface AuthResponse {
  access_token: string;
  token_type: string;
  user_id: string;
  email: string;
}

const TOKEN_KEY = "medilens_token";
const USER_KEY = "medilens_user";

export function getStoredToken(): string | null {
  return localStorage.getItem(TOKEN_KEY);
}

export function getStoredUser(): { user_id: string; email: string } | null {
  const raw = localStorage.getItem(USER_KEY);
  if (!raw) return null;
  try {
    return JSON.parse(raw) as { user_id: string; email: string };
  } catch {
    return null;
  }
}

export function storeSession(auth: AuthResponse): void {
  localStorage.setItem(TOKEN_KEY, auth.access_token);
  localStorage.setItem(
    USER_KEY,
    JSON.stringify({ user_id: auth.user_id, email: auth.email })
  );
}

export function clearSession(): void {
  localStorage.removeItem(TOKEN_KEY);
  localStorage.removeItem(USER_KEY);
}

async function apiFetch<T>(path: string, init: RequestInit = {}): Promise<T> {
  const token = getStoredToken();
  const headers = new Headers(init.headers);
  if (token && !headers.has("Authorization")) {
    headers.set("Authorization", `Bearer ${token}`);
  }
  if (!(init.body instanceof FormData) && !headers.has("Content-Type") && init.body) {
    headers.set("Content-Type", "application/json");
  }

  const res = await fetch(`/api${path}`, { ...init, headers });
  if (res.status === 204) {
    return undefined as T;
  }

  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const msg =
      (data as { error?: { message?: string } })?.error?.message ||
      `Request failed (${res.status})`;
    throw new Error(msg);
  }
  return data as T;
}

export const api = {
  searchDrugs: (q: string) =>
    apiFetch<DrugSearchResponse>(`/drugs/search?q=${encodeURIComponent(q)}`),
  getDrugLabel: (id: number) => apiFetch<DrugLabelResponse>(`/drugs/${id}/label`),
  scanImage: (file: File | Blob, filename = "capture.jpg") => {
    const form = new FormData();
    form.append("file", file, filename);
    return apiFetch<ScanResponse>("/scan/image", { method: "POST", body: form });
  },
  scanVoice: (transcript: string) =>
    apiFetch<ScanResponse>("/scan/voice", {
      method: "POST",
      body: JSON.stringify({ transcript }),
    }),
  confirmScan: (payload: {
    input_type: "text" | "voice" | "image";
    raw_input: string;
    matched_drug_id: number;
    confidence: number;
  }) =>
    apiFetch<{ confirmed_drug: DrugSummary; history_id: number; disclaimer: string }>(
      "/scan/confirm",
      { method: "POST", body: JSON.stringify(payload) }
    ),
  checkInteractions: (drugIds: number[]) =>
    apiFetch<InteractionCheckResponse>("/interactions/check", {
      method: "POST",
      body: JSON.stringify({ drug_ids: drugIds }),
    }),
  register: (email: string, password: string) =>
    apiFetch<AuthResponse>("/auth/register", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    }),
  login: (email: string, password: string) =>
    apiFetch<AuthResponse>("/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    }),
  deleteAccount: () => apiFetch<void>("/auth/me", { method: "DELETE" }),
  listCabinet: () => apiFetch<CabinetItem[]>("/cabinet"),
  addToCabinet: (drugId: number, note = "") =>
    apiFetch<CabinetItem>("/cabinet", {
      method: "POST",
      body: JSON.stringify({ drug_id: drugId, note }),
    }),
  removeFromCabinet: (itemId: number) =>
    apiFetch<void>(`/cabinet/${itemId}`, { method: "DELETE" }),
  listHistory: () => apiFetch<HistoryItem[]>("/history"),
  deleteHistoryItem: (itemId: number) =>
    apiFetch<void>(`/history/${itemId}`, { method: "DELETE" }),
  clearHistory: () => apiFetch<void>("/history", { method: "DELETE" }),
};
