/**
 * generateBdd.ts
 * --------------
 * Handles the /generate-bdd Copilot chat command.
 *
 * Flow:
 *   1. Extract description from user message
 *   2. Call local agent to get structured context + prompt
 *   3. Inject prompt into Copilot via LanguageModelChatMessage
 *   4. Stream Copilot response back to the chat
 */

import * as vscode from "vscode";
import { generateBdd } from "../utils/agentClient";

export async function handleGenerateBdd(
  request: vscode.ChatRequest,
  context: vscode.ChatContext,
  stream: vscode.ChatResponseStream,
  token: vscode.CancellationToken
): Promise<vscode.ChatResult> {

  const description = request.prompt.trim();

  if (!description) {
    stream.markdown(
      "**Usage:** `/generate-bdd <plain text description>`\n\n" +
      "**Example:** `/generate-bdd User with slight name variation should still match`"
    );
    return { metadata: { command: "generate-bdd" } };
  }

  // Step 1: Contact local agent
  stream.progress("Contacting local BDD agent…");
  let agentResponse: Awaited<ReturnType<typeof generateBdd>>;

  try {
    agentResponse = await generateBdd(description);
  } catch (err) {
    stream.markdown(
      `**Agent Error:** Could not reach the local agent service.\n\n` +
      `Make sure the agent is running:\n\`\`\`bash\ncd agent && python orchestrator.py\n\`\`\`\n\n` +
      `Error: \`${err instanceof Error ? err.message : String(err)}\``
    );
    return { metadata: { command: "generate-bdd", error: true } };
  }

  // Step 2: Show extracted context to user
  const entities = agentResponse.entities as Record<string, boolean>;
  const rules = agentResponse.rules as Record<string, boolean>;
  const detectedEntities = Object.keys(entities).filter((k) => entities[k]);
  const detectedRules = Object.keys(rules).filter((k) => rules[k]);

  stream.markdown(`### Extracted Context\n`);
  stream.markdown(`**Entities:** ${detectedEntities.length ? detectedEntities.join(", ") : "none detected"}\n`);
  stream.markdown(`**Rules:** ${detectedRules.length ? detectedRules.join(", ") : "none detected"}\n`);

  const similar = agentResponse.similar_scenarios as Array<{ scenario: string; feature: string }>;
  if (similar && similar.length > 0) {
    stream.markdown(`**Similar existing scenarios:** ${similar.map((s) => `\`${s.scenario}\``).join(", ")}\n`);
  }

  stream.markdown("\n---\n\n### Generated BDD Scenarios\n\n");

  // Step 3: Call Copilot with the prepared prompt
  const prompt = agentResponse.prompt as string;

  try {
    const [model] = await vscode.lm.selectChatModels({
      vendor: "copilot",
      family: "gpt-4o",
    });

    if (!model) {
      stream.markdown("**Error:** No Copilot language model available. Ensure GitHub Copilot is active.");
      return { metadata: { command: "generate-bdd", error: true } };
    }

    const messages = [
      vscode.LanguageModelChatMessage.User(prompt),
    ];

    const response = await model.sendRequest(messages, {}, token);

    // Step 4: Stream Copilot output
    let featureContent = "";
    for await (const chunk of response.text) {
      stream.markdown(chunk);
      featureContent += chunk;
    }

    // Offer to save the generated feature content
    stream.button({
      command: "copilot-bdd-agent.saveFeature",
      title: "$(save) Save as .feature file",
      arguments: [featureContent],
    });

  } catch (err) {
    if (err instanceof vscode.LanguageModelError) {
      stream.markdown(`**Copilot Error:** ${err.message} (${err.code})`);
    } else {
      stream.markdown(`**Unexpected error:** ${err instanceof Error ? err.message : String(err)}`);
    }
  }

  return { metadata: { command: "generate-bdd" } };
}
