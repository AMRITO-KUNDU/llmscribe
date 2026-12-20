import { Link } from "@tanstack/react-router";
import { ArrowDown, Github, Bot, ShieldCheck, Terminal } from "lucide-react";
import { CopyButton } from "@/components/site/copy-button";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { SITE } from "@/lib/site";

export function Hero() {
  return (
    <section className="paper-wash relative overflow-hidden">
      <div className="mx-auto grid max-w-6xl gap-12 px-5 py-16 sm:px-8 sm:py-20 lg:grid-cols-[minmax(0,1fr)_minmax(0,1.15fr)] lg:items-center lg:gap-10 lg:py-24">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <Badge>v{SITE.version} on PyPI</Badge>
            <Badge variant="outline" className="gap-1">
              <ShieldCheck className="size-3" /> Official MCP Registry
            </Badge>
            <Badge variant="outline" className="gap-1">
              <Bot className="size-3" /> MCP Server Built-in
            </Badge>
            <Badge variant="outline">Apache 2.0</Badge>
          </div>

          <h1 className="display mt-6 max-w-xl text-4xl text-fg sm:text-5xl lg:text-6xl">
            Stop rebuilding repository infrastructure for every agent.
          </h1>

          <p className="mt-5 max-w-md text-base leading-relaxed text-muted sm:text-lg">
            Every harness writes its own <code className="font-mono text-fg/90">ls</code>,{" "}
            <code className="font-mono text-fg/90">grep</code> and{" "}
            <code className="font-mono text-fg/90">read</code> — then gets path traversal,
            encodings, truncation and Windows wrong in its own way. LLMScribe is one safe,
            deterministic interface instead: map, search, read, dependencies, diff and write. One
            JSON, one error model, Linux, macOS and Windows.
          </p>

          <div className="mt-8 flex max-w-md items-center gap-2 rounded-lg border border-border bg-surface p-1.5 pl-4">
            <code className="min-w-0 flex-1 truncate font-mono text-sm text-primary">
              {SITE.install}
            </code>
            <CopyButton text={SITE.install} label="Copy" />
          </div>

          <div className="mt-5 flex flex-wrap items-center gap-3">
            <Button size="lg" asChild>
              <a href="#install">Get started</a>
            </Button>
            <Button size="lg" variant="outline" asChild>
              <Link to="/playground" className="gap-2">
                <Terminal className="size-4" />
                Try the playground
              </Link>
            </Button>
            <Button size="lg" variant="outline" asChild>
              <a href={SITE.github} target="_blank" rel="noreferrer">
                <Github className="size-4" />
                View source
              </a>
            </Button>
          </div>

          <p className="mt-6 text-sm text-subtle">
            Three ways to run: <code className="font-mono text-muted">llmscribe-mcp</code>,{" "}
            <code className="font-mono text-muted">llmscribe</code>,{" "}
            <code className="font-mono text-muted">Repository()</code>
          </p>
        </div>

        <div>
          <div className="overflow-hidden rounded-xl border border-border bg-surface p-2 shadow-panel">
            <img
              src="/demo.gif"
              alt="LLMScribe in a terminal: the project tree without .gitignore matches, two lines out of a file with a secret masked, and a dependency graph"
              width={960}
              height={540}
              className="h-auto w-full rounded-lg"
            />
          </div>
          <p className="mt-3 flex items-center gap-2 text-xs text-subtle">
            <ArrowDown className="size-3.5" />
            A real session — the output is the tool's, not a mockup.
          </p>
        </div>
      </div>
    </section>
  );
}
