"use client";

import { CopyButton } from "@/components/site/copy-button";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";

const MCP_CONFIG = `{
  "mcpServers": {
    "llmscribe": {
      "command": "llmscribe-mcp"
    }
  }
}`;

const CLI = `# read
llmscribe map
llmscribe map --depth 2
llmscribe overview
llmscribe search "authentication"
llmscribe read src/auth/service.py
llmscribe read-many src/auth/service.py src/api/login.py
llmscribe dependencies src/auth/service.py
llmscribe diff

# write
llmscribe write src/new.py --content 'def f(): ...'
llmscribe edit src/main.py --old 'retries = 3' --new 'retries = 5'
llmscribe mkdir src/generated
llmscribe cp src/main.py src/main.py.bak
llmscribe mv src/old.py src/new.py
llmscribe append CHANGELOG.md --content '- Fixed the thing'
llmscribe rm src/dead.py

# JSON output for scripts/AI agents
llmscribe search "auth" --json
llmscribe map --json`;

export function Interfaces() {
  return (
    <section id="interfaces" className="scroll-mt-20 border-t border-border">
      <div className="mx-auto max-w-6xl px-5 py-20 sm:px-8 sm:py-24">
        <p className="font-mono text-xs tracking-widest text-primary uppercase">Three interfaces</p>
        <h2 className="display mt-3 max-w-2xl text-3xl sm:text-4xl">
          Three ways in. One answer out.
        </h2>
        <p className="mt-4 max-w-xl text-muted">
          Install once. Use whichever fits the situation — MCP server for AI agents, CLI for
          terminal power users, or the Python API inside your own program.
        </p>

        <Tabs defaultValue="mcp" className="mt-10">
          <TabsList className="h-auto w-full max-w-2xl justify-start overflow-x-auto sm:w-auto sm:justify-center">
            <TabsTrigger value="mcp" className="px-3 sm:px-4">
              <span className="sm:hidden">MCP</span>
              <span className="hidden sm:inline">MCP Server</span>
            </TabsTrigger>
            <TabsTrigger value="cli" className="px-3 sm:px-4">
              CLI
            </TabsTrigger>
          </TabsList>

          <TabsContent value="mcp">
            <InterfaceCard
              title="llmscribe-mcp (For AI Agents)"
              blurb="The MCP server. Fourteen tools that read, search and change a project, with per-client setup in the Connect section."
              command={MCP_CONFIG}
              extra="Read: project_map, project_overview, search, read, read_many, project_dependencies, project_diff. Write: write_file, append_file, edit_file, create_directory, move_file, copy_file, delete_file. --read-only hides the write tools entirely."
            />
          </TabsContent>

          <TabsContent value="cli">
            <InterfaceCard
              title="llmscribe"
              blurb="Modern command-line interface: fourteen project commands, one per MCP tool, plus version and schema."
              command={CLI}
              extra="All commands support --json for machine-readable output"
            />
          </TabsContent>
        </Tabs>
      </div>
    </section>
  );
}

function InterfaceCard({
  title,
  blurb,
  command,
  extra,
}: {
  title: string;
  blurb: string;
  command: string;
  extra?: string;
}) {
  return (
    <div className="overflow-hidden rounded-xl border border-border bg-surface">
      <div className="flex flex-wrap items-start justify-between gap-3 border-b border-border px-5 py-4">
        <div>
          <p className="font-mono text-sm text-primary">{title}</p>
          <p className="mt-1 max-w-2xl text-sm text-muted">{blurb}</p>
          {extra ? <p className="mt-2 font-mono text-xs text-subtle">{extra}</p> : null}
        </div>
        <CopyButton text={command} />
      </div>
      <pre className="overflow-x-auto p-5 font-mono text-sm leading-relaxed text-fg/90">
        {command}
      </pre>
    </div>
  );
}
