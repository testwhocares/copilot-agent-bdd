/**
 * agentClient.ts
 * --------------
 * HTTP client for communicating with the local Python BDD agent service.
 */

import * as vscode from "vscode";

function getAgentUrl(): string {
  const config = vscode.workspace.getConfiguration("copilotBddAgent");
  return config.get<string>("agentUrl", "http://localhost:5000");
}

function getRepoRoot(): string {
  const config = vscode.workspace.getConfiguration("copilotBddAgent");
  const configured = config.get<string>("repoRoot", "");
  if (configured) return configured;
  // Fall back to first workspace folder
  return vscode.workspace.workspaceFolders?.[0]?.uri.fsPath ?? "";
}

export interface GenerateBddRequest {
  description: string;
  repo_root?: string;
}

export interface ImpactBddRequest {
  diff?: string;
  repo_root?: string;
  base_branch?: string;
}

export interface AgentResponse {
  type: string;
  prompt: string;
  [key: string]: unknown;
}

async function postJson(endpoint: string, body: object): Promise<AgentResponse> {
  const url = `${getAgentUrl()}${endpoint}`;
  const response = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });

  if (!response.ok) {
    const text = await response.text();
    throw new Error(`Agent request failed (${response.status}): ${text}`);
  }

  return response.json() as Promise<AgentResponse>;
}

export async function generateBdd(description: string): Promise<AgentResponse> {
  return postJson("/generate-bdd", {
    description,
    repo_root: getRepoRoot(),
  } satisfies GenerateBddRequest);
}

export async function impactBdd(diff?: string): Promise<AgentResponse> {
  const body: ImpactBddRequest = {
    repo_root: getRepoRoot(),
  };
  if (diff) {
    body.diff = diff;
  }
  return postJson("/impact-bdd", body);
}

export async function checkHealth(): Promise<boolean> {
  try {
    const url = `${getAgentUrl()}/health`;
    const response = await fetch(url);
    return response.ok;
  } catch {
    return false;
  }
}
