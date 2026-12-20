"use client";

import { CopyButton } from "@/components/site/copy-button";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { SITE } from "@/lib/site";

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

const EXE_BUILD = `# Build standalone LLMScribe-GUI.exe from source using PyInstaller:
pip install pyinstaller
python build_exe.py`;

export function Interfaces() {
  return (
    <section id="interfaces" className="scroll-mt-20 border-t border-border">
      <div className="mx-auto max-w-6xl px-5 py-20 sm:px-8 sm:py-24">
        <p className="font-mono text-xs tracking-widest text-primary uppercase">Four interfaces</p>
        <h2 className="display mt-3 max-w-2xl text-3xl sm:text-4xl">
          Four ways in. One answer out.
        </h2>
        <p className="mt-4 max-w-xl text-muted">
          Install once. Use whichever fits the situation — MCP server for AI agents, standalone EXE
          for non-tech users, CLI for terminal power users, and desktop GUI.
        </p>

        <Tabs defaultValue="mcp" className="mt-10">
          <TabsList className="h-auto w-full max-w-2xl justify-start overflow-x-auto sm:w-auto sm:justify-center">
            <TabsTrigger value="mcp" className="px-3 sm:px-4">
              <span className="sm:hidden">MCP</span>
              <span className="hidden sm:inline">MCP Server</span>
            </TabsTrigger>
            <TabsTrigger value="exe" className="px-3 sm:px-4">
              <span className="sm:hidden">EXE</span>
              <span className="hidden sm:inline">Standalone EXE</span>
            </TabsTrigger>
            <TabsTrigger value="gui" className="px-3 sm:px-4">
              <span className="sm:hidden">GUI</span>
              <span className="hidden sm:inline">Desktop GUI</span>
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

          <TabsContent value="exe">
            <InterfaceCard
              title="LLMScribe-GUI.exe (No Python Required)"
              blurb="Single-file standalone Windows executable for non-technical users. Download from GitHub Releases and double-click to launch immediately."
              command={EXE_BUILD}
              extra="Bundles Python, CustomTkinter, and dependencies into a self-contained ~29 MB binary."
            />
            <p className="mt-3 text-sm text-muted">
              No Python installed?{" "}
              <a
                className="text-primary underline underline-offset-4 hover:no-underline"
                href={SITE.releases}
                target="_blank"
                rel="noreferrer"
              >
                Download the latest LLMScribe-GUI.exe from GitHub Releases
              </a>
              .
            </p>
          </TabsContent>

          <TabsContent value="gui">
            <InterfaceCard
              title="llmscribe-gui"
              blurb="Modern CustomTkinter desktop window. Choose a folder, toggle Tree only, and click Generate to preview, copy, or open saved files."
              command="llmscribe-gui"
              extra="Also: llmscribe --gui  ·  python -m llmscribe.gui"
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
