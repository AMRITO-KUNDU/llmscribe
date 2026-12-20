"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import { Check, Copy, Play, RotateCcw, ShieldCheck } from "lucide-react";
import { PLAYGROUND_CALLS, PLAYGROUND_PATH, type PlaygroundCall } from "@/lib/playground-data";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";
import { toast } from "sonner";

const WRITE_TOOLS = new Set([
  "write_file",
  "edit_file",
  "append_file",
  "copy_file",
  "move_file",
  "create_directory",
  "delete_file",
]);

const MCP_SIGNATURE: Record<string, string> = {
  project_map: "project_map(path, depth=2)",
  project_overview: "project_overview(path, depth=1)",
  search: 'search(query="process_payment", path)',
  read: "read(file_path, start_line=1, end_line=12, path)",
  read_many: "read_many([file_path, ...], path)",
  project_dependencies: "project_dependencies(file_path, path)",
  project_diff: "project_diff(path)",
  write_file: "write_file(file_path, content, path)",
  edit_file: "edit_file(file_path, old_string, new_string, path)",
  create_directory: "create_directory(directory_path, path)",
  copy_file: "copy_file(source_path, destination_path, path)",
  move_file: "move_file(source_path, destination_path, path)",
  append_file: "append_file(file_path, content, path)",
  delete_file: "delete_file(file_path, path)",
};

type Phase = "idle" | "running" | "done";
type Format = "markdown" | "json";

export function Playground() {
  const [selectedId, setSelectedId] = useState("search");
  const [format, setFormat] = useState<Format>("markdown");
  const [phase, setPhase] = useState<Phase>("idle");
  const [visible, setVisible] = useState(0);
  const [copied, setCopied] = useState(false);
  const timer = useRef<number | null>(null);

  const call = useMemo<PlaygroundCall>(
    () => PLAYGROUND_CALLS.find((c) => c.id === selectedId) ?? PLAYGROUND_CALLS[0],
    [selectedId],
  );
  const text = format === "json" ? call.json : call.markdown;
  const lines = useMemo(() => text.split("\n"), [text]);
  const isWrite = WRITE_TOOLS.has(call.tool);

  const stop = () => {
    if (timer.current) {
      window.clearInterval(timer.current);
      timer.current = null;
    }
  };

  useEffect(() => stop, []);

  function reset(id = selectedId) {
    stop();
    setSelectedId(id);
    setPhase("idle");
    setVisible(0);
  }

  function run() {
    stop();
    setPhase("running");
    setVisible(0);
    const reduced =
      typeof window !== "undefined" &&
      window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (reduced) {
      setVisible(lines.length);
      setPhase("done");
      return;
    }
    let shown = 0;
    timer.current = window.setInterval(() => {
      shown += 2;
      setVisible(shown);
      if (shown >= lines.length) {
        stop();
        setVisible(lines.length);
        setPhase("done");
      }
    }, 26);
  }

  function switchFormat(next: Format) {
    setFormat(next);
    stop();
    // The other format was recorded in the same run, so show it in full rather than
    // making the visitor press Run again to see something that already exists.
    setVisible(next === format ? visible : 10_000);
    setPhase("done");
  }

  async function copyOutput() {
    try {
      await navigator.clipboard.writeText(text);
      setCopied(true);
      toast.success("Output copied");
      window.setTimeout(() => setCopied(false), 1600);
    } catch {
      toast.error("Could not copy");
    }
  }

  const shownLines = phase === "idle" ? [] : lines.slice(0, Math.max(1, visible));

  return (
    <div className="grid gap-6 lg:grid-cols-[320px_minmax(0,1fr)] lg:items-start">
      {/* the tool list */}
      <div className="overflow-hidden rounded-xl border border-border bg-surface">
        <div className="flex items-center justify-between border-b border-border px-4 py-3">
          <span className="font-mono text-xs tracking-widest text-primary uppercase">Tools</span>
          <span className="font-mono text-[11px] text-subtle">14 recorded</span>
        </div>
        <ul className="divide-y divide-border">
          {PLAYGROUND_CALLS.map((item) => {
            const active = item.id === selectedId;
            return (
              <li key={item.id}>
                <button
                  type="button"
                  onClick={() => reset(item.id)}
                  aria-current={active ? "true" : undefined}
                  className={cn(
                    "flex w-full items-baseline gap-2 px-4 py-2.5 text-left transition-colors",
                    active ? "bg-elevated" : "hover:bg-elevated/60",
                  )}
                >
                  <span
                    className={cn(
                      "mt-1 size-1.5 shrink-0 rounded-full",
                      WRITE_TOOLS.has(item.tool) ? "bg-destructive/70" : "bg-primary",
                      active ? "opacity-100" : "opacity-40",
                    )}
                    aria-hidden
                  />
                  <span className="min-w-0">
                    <span
                      className={cn(
                        "block truncate font-mono text-[13px]",
                        active ? "text-fg" : "text-muted",
                      )}
                    >
                      {item.tool}
                    </span>
                    <span className="mt-0.5 block truncate text-xs text-subtle">{item.title}</span>
                  </span>
                </button>
              </li>
            );
          })}
        </ul>
      </div>

      {/* the terminal */}
      <div className="min-w-0">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2">
            <Button size="sm" onClick={run} disabled={phase === "running"}>
              <Play className="size-3.5" />
              {phase === "idle" ? "Run" : "Run again"}
            </Button>
            <Button size="sm" variant="ghost" onClick={() => reset()}>
              <RotateCcw className="size-3.5" />
              Reset
            </Button>
          </div>
          <div
            className="flex items-center gap-1 rounded-lg border border-border bg-surface p-1"
            role="tablist"
            aria-label="Output format"
          >
            {(["markdown", "json"] as const).map((option) => (
              <button
                key={option}
                type="button"
                role="tab"
                aria-selected={format === option}
                onClick={() => switchFormat(option)}
                className={cn(
                  "rounded-md px-3 py-1 font-mono text-xs transition-colors",
                  format === option ? "bg-elevated text-fg" : "text-muted hover:text-fg",
                )}
              >
                {option === "markdown" ? "markdown" : "json"}
              </button>
            ))}
          </div>
        </div>

        <p className="mt-4 text-sm leading-relaxed text-muted">{call.blurb}</p>

        <div className="mt-4 overflow-hidden rounded-xl border border-border bg-surface">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-border px-4 py-2.5">
            <code className="min-w-0 truncate font-mono text-xs text-fg/90">
              <span className="text-primary">$</span> {call.cli} --path {PLAYGROUND_PATH}
            </code>
            <div className="flex items-center gap-2">
              {isWrite && (
                <span className="rounded-full border border-destructive/40 px-2 py-0.5 font-mono text-[10px] text-destructive">
                  write
                </span>
              )}
              <button
                type="button"
                onClick={copyOutput}
                className="flex items-center gap-1 font-mono text-[11px] text-subtle transition-colors hover:text-fg"
                aria-label="Copy this output"
              >
                {copied ? <Check className="size-3" /> : <Copy className="size-3" />}
                {copied ? "copied" : "copy"}
              </button>
            </div>
          </div>

          <pre
            className="h-[420px] overflow-auto px-4 py-3 font-mono text-[12.5px] leading-relaxed text-fg/90"
            aria-live="polite"
          >
            {phase === "idle" ? (
              <span className="text-subtle">
                {`Press Run. This replays what the server actually returned for `}
                <span className="text-muted">{call.tool}</span>
                {` on the fixture project.`}
              </span>
            ) : (
              <>
                {shownLines.join("\n")}
                {phase === "running" && <span className="text-primary">▍</span>}
              </>
            )}
          </pre>

          <div className="flex flex-wrap items-center justify-between gap-2 border-t border-border px-4 py-2.5">
            <code className="min-w-0 truncate font-mono text-[11px] text-subtle">
              MCP: {MCP_SIGNATURE[call.tool] ?? call.tool}
            </code>
            <span className="font-mono text-[11px] text-subtle">
              {phase === "idle" ? "not run" : `${shownLines.length} lines`}
            </span>
          </div>
        </div>

        <p className="mt-4 flex items-start gap-2 text-xs leading-relaxed text-subtle">
          <ShieldCheck className="mt-0.5 size-3.5 shrink-0 text-primary" aria-hidden />
          <span>
            Recorded, not simulated output: every line above was produced by the installed
            <span className="text-muted"> llmscribe </span> against the fixture project at
            <span className="text-muted"> {PLAYGROUND_PATH}</span>, then replayed here. This page is
            static — nothing runs in your browser and no file on your machine is touched. Reproduce
            any of it with <span className="text-muted">pip install llmscribe</span>.
          </span>
        </p>
      </div>
    </div>
  );
}
