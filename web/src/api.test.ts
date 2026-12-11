import { describe, expect, it } from "vitest";
import { ApiError, CasefileApi } from "./api";

interface Call {
  url: string;
  init?: RequestInit;
}

function mockFetch(status: number, body: unknown, calls: Call[] = []) {
  return async (url: string, init?: RequestInit) => {
    calls.push({ url, init });
    return new Response(typeof body === "string" ? body : JSON.stringify(body), {
      status,
      headers: { "Content-Type": "application/json" },
    });
  };
}

describe("CasefileApi", () => {
  it("creates a case with seed and difficulty", async () => {
    const calls: Call[] = [];
    const api = new CasefileApi("/api", mockFetch(201, { id: "x1", seed: 5 }, calls));
    const c = await api.createCase({ seed: 5, difficulty: "hard" });
    expect(c).toMatchObject({ id: "x1", seed: 5 });
    expect(calls[0].url).toBe("/api/cases");
    expect(calls[0].init?.method).toBe("POST");
    expect(JSON.parse(calls[0].init?.body as string)).toEqual({ seed: 5, difficulty: "hard" });
  });

  it("omits unset options", async () => {
    const calls: Call[] = [];
    const api = new CasefileApi("/api", mockFetch(201, {}, calls));
    await api.createCase();
    expect(JSON.parse(calls[0].init?.body as string)).toEqual({});
  });

  it("hits the right endpoints", async () => {
    const calls: Call[] = [];
    const api = new CasefileApi("http://h", mockFetch(200, {}, calls));
    await api.getCase("a b");
    await api.accuse("id1", 2, 3);
    await api.hint("id1");
    await api.solution("id1");
    await api.health();
    expect(calls.map((c) => c.url)).toEqual([
      "http://h/cases/a%20b",
      "http://h/cases/id1/accuse",
      "http://h/cases/id1/hint",
      "http://h/cases/id1/solution",
      "http://h/health",
    ]);
    expect(JSON.parse(calls[1].init?.body as string)).toEqual({ culprit: 2, weapon: 3 });
    expect(calls[2].init?.method).toBe("POST");
  });

  it("raises ApiError with the server detail", async () => {
    const api = new CasefileApi("/api", mockFetch(403, { detail: "make an accusation first" }));
    await expect(api.solution("x")).rejects.toMatchObject({
      status: 403,
      message: "make an accusation first",
    });
  });

  it("handles non-JSON errors and network failures", async () => {
    const api = new CasefileApi("/api", mockFetch(500, "oops"));
    await expect(api.getCase("x")).rejects.toBeInstanceOf(ApiError);
    const down = new CasefileApi("/api", async () => {
      throw new Error("ECONNREFUSED");
    });
    await expect(down.health()).rejects.toMatchObject({ status: 0 });
  });

  it("stringifies structured validation errors", async () => {
    const api = new CasefileApi("/api", mockFetch(422, { detail: [{ msg: "bad" }] }));
    await expect(api.accuse("x", 99, 0)).rejects.toMatchObject({ status: 422 });
  });
});
