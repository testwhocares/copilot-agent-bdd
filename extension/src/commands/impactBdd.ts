/**
 * impactBdd.ts
 * ------------
 * Handles the /impact-bdd Copilot chat command.
 *
 * Flow:
 *   1. Get current git diff from the workspace (via vscode git API or provided text)
 *   2. Call local agent to build impact mapping + Copilot prompt
 *   3. Pass prompt to Copilot
 *   4. Parse and render structured JSON response
 */

import * as vscode from "vscode";
import { impactBdd } from "../utils/agentClient";

interface ImpactedScenario {
  scenario: string;
  feature: string;
  reason: string;
  confidence: "high" | "medium" | "low";
}

interface NotImpactedScenario {
  scenario: string;
  feature: string;
  reason: string;
}

interface ImpactResult {
  impacted: ImpactedScenario[];
  not_impacted: NotImpactedScenario[];
}

const CONFIDENCE_ICON: Record<string, string> = {
  high: "🔴",
  medium: "🟡",
  low: "🟢",
};

export async function handleImpactBdd(
  request: vscode.ChatRequest,
  context: vscode.ChatContext,
  stream: vscode.ChatResponseStream,
  token: vscode.CancellationToken
): Promise<vscode.ChatResult> {

  // The user may optionally paste a diff in the message; otherwise we auto-detect
  const userProvidedDiff = request.prompt.trim().startsWith("diff --git")
    ? request.prompt.trim()
    : undefined;

  stream.progress("Analysing code changes with local agent…");

  let agentResponse: Awaited<ReturnType<typeof impactBdd>>;

  try {
    agentResponse = await impactBdd(userProvidedDiff);
  } catch (err) {
    stream.markdown(
      `**Agent Error:** Could not reach the local agent service.\n\n` +
      `Make sure the agent is running:\n\`\`\`bash\ncd agent && python orchestrator.py\n\`\`\`\n\n` +
      `Error: \`${err instanceof Error ? err.message : String(err)}\``
    );
    return { metadata: { command: "impact-bdd", error: true } };
  }

  // Show changed files summary
  const changedFiles = agentResponse.changed_files as Array<{
    path: string;
    change_type: string;
    methods: string[];
  }>;

  if (!changedFiles || changedFiles.length === 0) {
    stream.markdown("**No changed Java files detected.** Ensure there are uncommitted changes in the repository.");
    return { metadata: { command: "impact-bdd" } };
  }

  stream.markdown("### Changed Files\n");
  for (const file of changedFiles) {
    const methods = file.methods.length > 0 ? ` (methods: \`${file.methods.join("`, `")}\`)` : "";
    stream.markdown(`- \`${file.path}\` [${file.change_type}]${methods}\n`);
  }

  stream.markdown("\n---\n\n### Copilot Impact Analysis\n\n");
  stream.progress("Asking Copilot to determine impacted scenarios…");

  // Build Copilot prompt
  const prompt = agentResponse.prompt as string;

  try {
    const [model] = await vscode.lm.selectChatModels({
      vendor: "copilot",
      family: "gpt-4o",
    });

    if (!model) {
      stream.markdown("**Error:** No Copilot language model available.");
      return { metadata: { command: "impact-bdd", error: true } };
    }

    const messages = [
      vscode.LanguageModelChatMessage.User(prompt),
    ];

    const response = await model.sendRequest(messages, {}, token);

    // Collect full response
    let rawJson = "";
    for await (const chunk of response.text) {
      rawJson += chunk;
    }

    // Parse and render the structured JSON
    try {
      // Extract JSON from possible markdown code block
      const jsonMatch = rawJson.match(/```(?:json)?\s*([\s\S]*?)```/) ??
                        rawJson.match(/(\{[\s\S]*\})/);
      const jsonStr = jsonMatch ? jsonMatch[1] : rawJson;
      const result = JSON.parse(jsonStr) as ImpactResult;

      _renderImpactResult(stream, result);
    } catch {
      // If JSON parse fails, render raw
      stream.markdown("*(Could not parse structured JSON – showing raw response)*\n\n");
      stream.markdown(rawJson);
    }

  } catch (err) {
    if (err instanceof vscode.LanguageModelError) {
      stream.markdown(`**Copilot Error:** ${err.message} (${err.code})`);
    } else {
      stream.markdown(`**Unexpected error:** ${err instanceof Error ? err.message : String(err)}`);
    }
  }

  return { metadata: { command: "impact-bdd" } };
}


function _renderImpactResult(
  stream: vscode.ChatResponseStream,
  result: ImpactResult
): void {
  const impacted = result.impacted ?? [];
  const notImpacted = result.not_impacted ?? [];

  stream.markdown(`### Impact Summary\n`);
  stream.markdown(`- **Impacted scenarios:** ${impacted.length}\n`);
  stream.markdown(`- **Not impacted:** ${notImpacted.length}\n\n`);

  if (impacted.length > 0) {
    stream.markdown(`### ⚠️ Impacted Scenarios\n\n`);
    for (const s of impacted) {
      const icon = CONFIDENCE_ICON[s.confidence] ?? "⚪";
      stream.markdown(
        `**${icon} ${s.scenario}** *(${s.feature})*\n` +
        `> ${s.reason}\n` +
        `> Confidence: **${s.confidence}**\n\n`
      );
    }
  }

  if (notImpacted.length > 0) {
    stream.markdown(`<details>\n<summary>✅ Not Impacted Scenarios (${notImpacted.length})</summary>\n\n`);
    for (const s of notImpacted) {
      stream.markdown(`- **${s.scenario}** *(${s.feature})*: ${s.reason}\n`);
    }
    stream.markdown(`\n</details>\n`);
  }
}
