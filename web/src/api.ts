import type {
  AccuseResult,
  Difficulty,
  HintResult,
  PublicCase,
  Solution,
} from "./types";

export class ApiError extends Error {
  constructor(
    public status: number,
    message: string,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

type FetchFn = (input: string, init?: RequestInit) => Promise<Response>;

export interface CreateCaseOptions {
  seed?: number;
  difficulty?: Difficulty;
}

export class CasefileApi {
  constructor(
    private base = "/api",
    private fetchFn: FetchFn = (input, init) => fetch(input, init),
  ) {}

  private async request<T>(path: string, init?: RequestInit): Promise<T> {
    let res: Response;
    try {
      res = await this.fetchFn(`${this.base}${path}`, {
        ...init,
        headers: { "Content-Type": "application/json", ...(init?.headers ?? {}) },
      });
    } catch (err) {
      throw new ApiError(0, `Network error: ${(err as Error).message}`);
    }
    if (!res.ok) {
      let detail = res.statusText;
      try {
        const body = await res.json();
        detail = typeof body.detail === "string" ? body.detail : JSON.stringify(body.detail);
      } catch {
        /* non-JSON error body */
      }
      throw new ApiError(res.status, detail || `HTTP ${res.status}`);
    }
    return (await res.json()) as T;
  }

  health(): Promise<{ status: string; version: string }> {
    return this.request("/health");
  }

  createCase(opts: CreateCaseOptions = {}): Promise<PublicCase> {
    const body: Record<string, unknown> = {};
    if (opts.seed !== undefined) body.seed = opts.seed;
    if (opts.difficulty) body.difficulty = opts.difficulty;
    return this.request("/cases", { method: "POST", body: JSON.stringify(body) });
  }

  getCase(id: string): Promise<PublicCase> {
    return this.request(`/cases/${encodeURIComponent(id)}`);
  }

  accuse(id: string, culprit: number, weapon: number): Promise<AccuseResult> {
    return this.request(`/cases/${encodeURIComponent(id)}/accuse`, {
      method: "POST",
      body: JSON.stringify({ culprit, weapon }),
    });
  }

  hint(id: string): Promise<HintResult> {
    return this.request(`/cases/${encodeURIComponent(id)}/hint`, { method: "POST" });
  }

  solution(id: string): Promise<Solution> {
    return this.request(`/cases/${encodeURIComponent(id)}/solution`);
  }
}

export const api = new CasefileApi();
