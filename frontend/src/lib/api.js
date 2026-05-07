const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";

async function request(path, options = {}) {
  const response = await fetch(`${API_BASE_URL}${path}`, options);
  if (!response.ok) {
    const message = await response.text();
    throw new Error(message || `Request failed: ${response.status}`);
  }
  return response.json();
}

export async function getHealth() {
  return request("/health");
}

export async function getPrompt() {
  return request("/prompt");
}

export async function updatePrompt(systemPrompt) {
  return request("/update-prompt", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ system_prompt: systemPrompt }),
  });
}

export async function uploadDocument(file) {
  const form = new FormData();
  form.append("file", file);
  return request("/upload-doc", {
    method: "POST",
    body: form,
  });
}

export async function listDocuments() {
  return request("/documents");
}

export async function deleteDocument(documentId) {
  return request(`/documents/${encodeURIComponent(documentId)}`, {
    method: "DELETE",
  });
}

export async function getDocumentSelection() {
  return request("/documents/selection");
}

export async function updateDocumentSelection(documentIds) {
  return request("/documents/selection", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ document_ids: documentIds }),
  });
}

export async function askQuery(query, topK, documentIds = null) {
  return request("/query", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ query, top_k: topK, document_ids: documentIds }),
  });
}

export async function createLiveKitToken(room, identity) {
  return request("/livekit/token", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ room, identity }),
  });
}
