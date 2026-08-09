import type { ChatResponse, CorpusAnalytics, Document } from "./types";

const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_URL}${path}`, init);
  if (!response.ok) {
    const body = await response.text();
    throw new Error(body || `Request failed with ${response.status}`);
  }
  return response.json() as Promise<T>;
}

export function askTEIR(message: string, conversationId = "demo-conversation") {
  return request<ChatResponse>("/api/chat", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ message, conversation_id: conversationId, user_id: "demo-user" }),
  });
}

export function getDocuments() {
  return request<Document[]>("/api/documents?user_id=demo-user");
}

export function uploadDocument(file: File) {
  const body = new FormData();
  body.append("file", file);
  body.append("user_id", "demo-user");
  return request<Document>("/api/documents", { method: "POST", body });
}

export function getAnalytics() {
  return request<CorpusAnalytics>("/api/analytics?user_id=demo-user");
}
