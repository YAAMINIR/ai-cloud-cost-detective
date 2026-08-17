import React from "react";

interface Props {
  steps: string[];
  activeIndex: number;
  errored?: boolean;
}

export default function ProgressTracker({ steps, activeIndex, errored }: Props) {
  return (
    <ol className="space-y-3">
      {steps.map((step, idx) => {
        const isDone = idx < activeIndex || (idx === activeIndex && errored === false && activeIndex === steps.length - 1);
        const isActive = idx === activeIndex && !errored;
        const isError = errored && idx === activeIndex;

        return (
          <li key={step} className="flex items-center gap-3">
            <span
              className={
                "flex h-6 w-6 flex-shrink-0 items-center justify-center rounded-full text-xs font-semibold transition-colors " +
                (isError
                  ? "bg-red-500/20 text-red-400"
                  : isDone || idx < activeIndex
                  ? "bg-accent text-white"
                  : isActive
                  ? "animate-pulse bg-accent/40 text-white"
                  : "bg-border text-gray-500")
              }
            >
              {isError ? "!" : idx < activeIndex ? "✓" : idx + 1}
            </span>
            <span
              className={
                idx <= activeIndex ? "text-gray-100" : "text-gray-500"
              }
            >
              {step}
            </span>
          </li>
        );
      })}
    </ol>
  );
}
