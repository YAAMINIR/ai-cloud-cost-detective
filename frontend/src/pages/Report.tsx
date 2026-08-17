import React, { useEffect, useState } from "react";
import { useLocation, useParams } from "react-router-dom";
import * as api from "../api/client";
import type { AnalysisResult, Severity } from "../types";

const SEVERITY_STYLES: Record<Severity, string> = {
  high: "bg-red-500/15 text-red-400 border-red-500/30",
  medium: "bg-yellow-500/15 text-yellow-400 border-yellow-500/30",
  low: "bg-green-500/15 text-green-400 border-green-500/30",
};

function CopyableCommand({ command }: { command: string }) {
  const [copied, setCopied] = useState(false);

  async function handleCopy() {
    try {
      await navigator.clipboard.writeText(command);
      setCopied(true);
      setTimeout(() => setCopied(false), 1500);
    } catch {
      // clipboard not available
    }
  }

  return (
    <div className="relative mt-2 rounded-md bg-bg border border-border p-3">
      <code className="block overflow-x-auto whitespace-pre text-xs text-gray-300">{command}</code>
      <button
        onClick={handleCopy}
        className="absolute right-2 top-2 rounded border border-border bg-panel px-2 py-1 text-xs text-gray-300 hover:text-white"
      >
        {copied ? "Copied!" : "Copy"}
      </button>
    </div>
  );
}

export default function Report() {
  const { id } = useParams<{ id: string }>();
  const location = useLocation() as { state?: { result?: AnalysisResult; resourceGroup?: string } };

  const [result, setResult] = useState<AnalysisResult | null>(location.state?.result ?? null);
  const [resourcesScanned, setResourcesScanned] = useState<number | null>(null);
  const [loading, setLoading] = useState(!location.state?.result);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (result || !id) {
      setLoading(false);
      return;
    }
    api
      .getAnalysis(id)
      .then((res) => {
        setResult(res.analysis_result);
        setResourcesScanned(res.resources_scanned);
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load analysis"))
      .finally(() => setLoading(false));
  }, [id, result]);

  if (loading) return <p className="p-10 text-gray-400">Loading report...</p>;
  if (error) return <p className="p-10 text-red-400">{error}</p>;
  if (!result) return <p className="p-10 text-gray-400">No report data available.</p>;

  return (
    <div className="mx-auto max-w-4xl px-6 py-10">
      <h1 className="mb-6 text-2xl font-semibold text-white">Analysis Report</h1>

      <div className="mb-8 grid grid-cols-1 gap-4 sm:grid-cols-3">
        <div className="rounded-lg border border-border bg-panel p-4">
          <p className="text-xs uppercase text-gray-500">Resources scanned</p>
          <p className="mt-1 text-2xl font-semibold text-white">
            {resourcesScanned ?? "—"}
          </p>
        </div>
        <div className="rounded-lg border border-border bg-panel p-4">
          <p className="text-xs uppercase text-gray-500">Issues found</p>
          <p className="mt-1 text-2xl font-semibold text-white">{result.issues.length}</p>
        </div>
        <div className="rounded-lg border border-border bg-panel p-4">
          <p className="text-xs uppercase text-gray-500">Estimated savings</p>
          <p className="mt-1 text-2xl font-semibold text-green-400">{result.estimated_savings}</p>
        </div>
      </div>

      <div className="mb-8 rounded-lg border border-border bg-panel p-6">
        <h2 className="mb-2 text-sm font-medium text-gray-300">Summary</h2>
        <p className="text-gray-200">{result.summary}</p>
      </div>

      <h2 className="mb-4 text-lg font-medium text-white">Issues</h2>
      <div className="space-y-4">
        {result.issues.length === 0 && (
          <p className="text-gray-500">No issues found. Your resource group looks efficient.</p>
        )}
        {result.issues.map((issue, idx) => (
          <div key={idx} className="rounded-lg border border-border bg-panel p-5">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <p className="font-medium text-white">{issue.resource_name}</p>
                <p className="text-xs text-gray-500">
                  {issue.resource_type} · {issue.issue_type}
                </p>
              </div>
              <span
                className={`rounded-full border px-3 py-1 text-xs font-medium capitalize ${SEVERITY_STYLES[issue.severity]}`}
              >
                {issue.severity}
              </span>
            </div>
            <p className="mt-3 text-sm text-gray-300">{issue.explanation}</p>
            <CopyableCommand command={issue.fix_command} />
          </div>
        ))}
      </div>
    </div>
  );
}
