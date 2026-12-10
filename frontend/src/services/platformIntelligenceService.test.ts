import { afterEach, describe, expect, it, vi } from "vitest";
import { platformIntelligenceService } from "@/services/platformIntelligenceService";

describe("platformIntelligenceService", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("fetches recommendations with limit and optional category", async () => {
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      status: 200,
      json: async () => ({ strategy: "hybrid", total: 1, items: [] }),
    });
    vi.stubGlobal("fetch", fetchMock);

    const res = await platformIntelligenceService.getRecommendations(8, "audio");
    expect(res.strategy).toBe("hybrid");
    expect(fetchMock).toHaveBeenCalledWith(
      "/api/v1/recommendations/feed?limit=8&category=audio",
      expect.any(Object)
    );
  });

  it("posts budget optimization and DLQ replay requests", async () => {
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      status: 200,
      json: async () => ({ attempted: 2, recovered: 2, rescheduled: 0, poisoned: 0, dlq_stats: {} }),
    });
    vi.stubGlobal("fetch", fetchMock);

    const replay = await platformIntelligenceService.replayPipelineDLQ();
    expect(replay.recovered).toBe(2);
    expect(fetchMock).toHaveBeenCalledWith(
      "/api/v1/pipelines/dlq/replay",
      expect.objectContaining({ method: "POST" })
    );
  });
});
