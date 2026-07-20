import { afterEach, describe, expect, it, vi } from "vitest";
import { api } from "./api";

afterEach(() => {
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
});

describe("typed API boundary", () => {
  it("sends only session, item, and selected choice when grading", async () => {
    const fetchMock = vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(JSON.stringify({ correct: false }), {
        status: 200,
        headers: { "content-type": "application/json" }
      })
    );
    await api.attempt("product_session_1", "item_v3", "choice_a");
    expect(fetchMock).toHaveBeenCalledOnce();
    const [, options] = fetchMock.mock.calls[0]!;
    expect(JSON.parse(String(options?.body))).toEqual({
      session_id: "product_session_1",
      item_id: "item_v3",
      choice_id: "choice_a"
    });
    expect(String(options?.body)).not.toContain("correct_choice");
  });

  it("maps server failures to a stable message", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(JSON.stringify({ detail: "Unknown or withdrawn item" }), {
        status: 404,
        headers: { "content-type": "application/json" }
      })
    );
    await expect(api.hint("product_session_1", "missing")).rejects.toThrow(
      "Unknown or withdrawn item"
    );
  });

  it("submits only derived teach-back text and never raw media", async () => {
    const fetchMock = vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(JSON.stringify({ claims: [] }), {
        status: 200,
        headers: { "content-type": "application/json" }
      })
    );
    await api.teachBack("product_session_1", "Velocity and acceleration are signed.");
    const [, options] = fetchMock.mock.calls[0]!;
    expect(JSON.parse(String(options?.body))).toEqual({
      session_id: "product_session_1",
      media_kind: "text",
      derived_text: "Velocity and acceleration are signed."
    });
    expect(String(options?.body)).not.toContain("raw_media");
  });

  it("fails closed when required browser cache revocation cannot be confirmed", async () => {
    vi.stubGlobal("caches", undefined);
    await expect(api.revokeCachedPaths(["/api/v1/demo"])).rejects.toThrow(
      "Cache API is unavailable"
    );
  });
});
