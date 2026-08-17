import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import * as api from "../api/client";
import type { HistoryItem } from "../types";

const STATUS_STYLES: Record<string, string> = {
  complete: "text-green-400",
  in_progress: "text-yellow-400",
  failed: "text-red-400",
};

export default function History() {
  const [items, setItems] = useState<HistoryItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .getHistory()
      .then((res) => setItems(res.analyses))
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load history"))
      .finally(() => setLoading(false));
  }, []);

  return (
    <div className="mx-auto max-w-4xl px-6 py-10">
      <h1 className="mb-6 text-2xl font-semibold text-white">History</h1>

      {loading && <p className="text-gray-400">Loading...</p>}
      {error && <p className="text-red-400">{error}</p>}
      {!loading && items.length === 0 && (
        <p className="text-gray-500">No analyses yet. Run one from the Dashboard.</p>
      )}

      <div className="space-y-3">
        {items.map((item) => (
          <Link
            key={item.id}
            to={item.status === "complete" ? `/report/${item.id}` : "#"}
            className={`block rounded-lg border border-border bg-panel p-4 transition-colors ${
              item.status === "complete" ? "hover:border-accent" : "cursor-not-allowed opacity-70"
            }`}
          >
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <p className="font-medium text-white">{item.resource_group}</p>
                <p className="text-xs text-gray-500">
                  {new Date(item.created_at).toLocaleString()}
                </p>
              </div>
              <div className="flex items-center gap-4 text-sm">
                <span className="text-gray-400">{item.issues_found} issues</span>
                <span className="text-green-400">{item.estimated_savings || "—"}</span>
                <span className={STATUS_STYLES[item.status] ?? "text-gray-400"}>
                  {item.status}
                </span>
              </div>
            </div>
          </Link>
        ))}
      </div>
    </div>
  );
}
