import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import * as api from "../api/client";
import ProgressTracker from "../components/ProgressTracker";
import type { AnalysisResult, ProgressMessage, ResourceGroup } from "../types";

const STEPS = [
  "Fetching resource groups...",
  "Scanning resources...",
  "Analyzing costs with AI...",
  "Storing results...",
  "Analysis complete",
];

export default function Dashboard() {
  const navigate = useNavigate();
  const [groups, setGroups] = useState<ResourceGroup[]>([]);
  const [selected, setSelected] = useState("");
  const [loadingGroups, setLoadingGroups] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [running, setRunning] = useState(false);
  const [activeIndex, setActiveIndex] = useState(0);
  const [wsError, setWsError] = useState(false);

  useEffect(() => {
    api
      .getResourceGroups()
      .then((res) => {
        setGroups(res.resource_groups);
        if (res.resource_groups.length > 0) setSelected(res.resource_groups[0].name);
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load resource groups"))
      .finally(() => setLoadingGroups(false));
  }, []);

  async function runAnalysis() {
    if (!selected) return;
    setError(null);
    setWsError(false);
    setRunning(true);
    setActiveIndex(0);

    try {
      const { analysis_id } = await api.startAnalysis(selected);
      const socket = api.connectProgressSocket(analysis_id);

      socket.onmessage = (event) => {
        const data: ProgressMessage = JSON.parse(event.data);
        const idx = STEPS.findIndex((s) => s === data.message) ;
        if (idx >= 0) setActiveIndex(idx);

        if (data.stage === "complete" && data.result) {
          socket.close();
          const result: AnalysisResult = data.result;
          navigate(`/report/${analysis_id}`, { state: { result, analysisId: analysis_id } });
        }

        if (data.stage === "error") {
          setWsError(true);
          setError(data.message);
          socket.close();
          setRunning(false);
        }
      };

      socket.onerror = () => {
        setWsError(true);
        setError("Lost connection to progress stream.");
        setRunning(false);
      };
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to start analysis");
      setRunning(false);
    }
  }

  return (
    <div className="mx-auto max-w-2xl px-6 py-10">
      <h1 className="mb-2 text-2xl font-semibold text-white">Run a cost analysis</h1>
      <p className="mb-8 text-gray-400">
        Select an Azure resource group to scan for over-provisioning, unused resources, and
        misconfigurations.
      </p>

      <div className="rounded-lg border border-border bg-panel p-6">
        <label className="mb-1 block text-sm text-gray-400">Resource group</label>
        {loadingGroups ? (
          <p className="text-gray-500">Loading resource groups...</p>
        ) : groups.length === 0 ? (
          <p className="text-gray-500">
            No resource groups found. Make sure you're logged in with `az login`.
          </p>
        ) : (
          <select
            value={selected}
            onChange={(e) => setSelected(e.target.value)}
            disabled={running}
            className="w-full rounded-md border border-border bg-bg px-3 py-2 text-white outline-none focus:border-accent"
          >
            {groups.map((g) => (
              <option key={g.name} value={g.name}>
                {g.name} ({g.location})
              </option>
            ))}
          </select>
        )}

        {error && <p className="mt-3 text-sm text-red-400">{error}</p>}

        <button
          onClick={runAnalysis}
          disabled={running || !selected}
          className="mt-4 w-full rounded-md bg-accent px-4 py-2 font-medium text-white hover:bg-accent/90 disabled:opacity-50"
        >
          {running ? "Running analysis..." : "Run Analysis"}
        </button>
      </div>

      {running && (
        <div className="mt-6 rounded-lg border border-border bg-panel p-6">
          <h2 className="mb-4 text-sm font-medium text-gray-300">Progress</h2>
          <ProgressTracker steps={STEPS} activeIndex={activeIndex} errored={wsError} />
        </div>
      )}
    </div>
  );
}
