/**
 * extension.ts
 * ------------
 * VSCode extension entry point.
 * Registers the @bdd Copilot chat participant with two commands:
 *   /generate-bdd  – generate Gherkin scenarios from plain text
 *   /impact-bdd    – identify BDD scenarios impacted by code changes
 */

import * as vscode from "vscode";
import { handleGenerateBdd } from "./commands/generateBdd";
import { handleImpactBdd } from "./commands/impactBdd";
import { checkHealth } from "./utils/agentClient";

const PARTICIPANT_ID = "copilot-bdd-agent.bdd";

export function activate(context: vscode.ExtensionContext): void {
  console.log("Copilot BDD Agent extension activating…");

  // ------------------------------------------------------------------
  // Register chat participant
  // ------------------------------------------------------------------
  const participant = vscode.chat.createChatParticipant(
    PARTICIPANT_ID,
    requestHandler
  );

  participant.iconPath = vscode.Uri.joinPath(context.extensionUri, "icon.png");

  // ------------------------------------------------------------------
  // Register auxiliary commands
  // ------------------------------------------------------------------
  context.subscriptions.push(
    vscode.commands.registerCommand(
      "copilot-bdd-agent.saveFeature",
      async (content: string) => {
        const uri = await vscode.window.showSaveDialog({
          filters: { "Gherkin Feature": ["feature"] },
          defaultUri: vscode.Uri.file("generated.feature"),
        });
        if (uri) {
          await vscode.workspace.fs.writeFile(uri, Buffer.from(content, "utf-8"));
          vscode.window.showInformationMessage(`Feature file saved: ${uri.fsPath}`);
        }
      }
    ),

    vscode.commands.registerCommand(
      "copilot-bdd-agent.checkAgent",
      async () => {
        const healthy = await checkHealth();
        if (healthy) {
          vscode.window.showInformationMessage("BDD Agent is running and healthy.");
        } else {
          vscode.window.showWarningMessage(
            "BDD Agent is not reachable. Start it with: cd agent && python orchestrator.py"
          );
        }
      }
    ),
  );

  context.subscriptions.push(participant);

  // Check agent on startup (non-blocking)
  checkHealth().then((healthy) => {
    if (!healthy) {
      vscode.window.showWarningMessage(
        "Copilot BDD Agent: local agent service not running. " +
        "Start it with `cd agent && python orchestrator.py`.",
        "Dismiss"
      );
    }
  });

  console.log("Copilot BDD Agent extension activated.");
}

// ---------------------------------------------------------------------------
// Request handler
// ---------------------------------------------------------------------------

async function requestHandler(
  request: vscode.ChatRequest,
  context: vscode.ChatContext,
  stream: vscode.ChatResponseStream,
  token: vscode.CancellationToken
): Promise<vscode.ChatResult> {

  switch (request.command) {
    case "generate-bdd":
      return handleGenerateBdd(request, context, stream, token);

    case "impact-bdd":
      return handleImpactBdd(request, context, stream, token);

    default:
      return handleDefaultHelp(stream);
  }
}

function handleDefaultHelp(stream: vscode.ChatResponseStream): vscode.ChatResult {
  stream.markdown(
    "## Copilot BDD Agent\n\n" +
    "Available commands:\n\n" +
    "- **`/generate-bdd <description>`** – Generate Gherkin BDD scenarios from a plain-text description.\n" +
    "  > Example: `@bdd /generate-bdd User with slight name variation should still match`\n\n" +
    "- **`/impact-bdd`** – Identify BDD scenarios impacted by current uncommitted code changes.\n" +
    "  > Example: `@bdd /impact-bdd`\n\n" +
    "Make sure the local agent is running before using these commands.\n"
  );
  return { metadata: { command: "help" } };
}

export function deactivate(): void {
  console.log("Copilot BDD Agent extension deactivated.");
}
