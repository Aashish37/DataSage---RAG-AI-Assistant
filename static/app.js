const uploadForm = document.querySelector("#upload-form");
const queryForm = document.querySelector("#query-form");
const messages = document.querySelector("#messages");
const documentsList = document.querySelector("#documents");

function addMessage(text, role = "assistant", sources = []) {
  const message = document.createElement("article");
  message.className = `message ${role}`;
  message.textContent = text;

  for (const source of sources) {
    const sourceEl = document.createElement("div");
    sourceEl.className = "source";
    sourceEl.textContent = `${source.file_name} • relevance ${source.score.toFixed(2)}\n${source.preview}`;
    message.appendChild(sourceEl);
  }

  messages.appendChild(message);
  messages.scrollTop = messages.scrollHeight;
}

async function refreshDocuments() {
  const response = await fetch("/documents");
  const data = await response.json();
  documentsList.innerHTML = "";

  if (!data.documents.length) {
    const item = document.createElement("li");
    item.textContent = "No documents indexed yet.";
    documentsList.appendChild(item);
    return;
  }

  for (const documentInfo of data.documents) {
    const item = document.createElement("li");
    item.innerHTML = `${documentInfo.file_name}<small>${documentInfo.source_type.toUpperCase()} • ${documentInfo.chunks} chunks</small>`;
    documentsList.appendChild(item);
  }
}

uploadForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const files = document.querySelector("#files").files;
  if (!files.length) return;

  const button = uploadForm.querySelector("button");
  button.disabled = true;
  const formData = new FormData();
  for (const file of files) formData.append("files", file);

  try {
    const response = await fetch("/ingest", { method: "POST", body: formData });
    if (!response.ok) throw new Error(await response.text());
    const data = await response.json();
    addMessage(`Ingested ${data.documents.length} file(s) into ${data.total_chunks} searchable chunks.`);
    await refreshDocuments();
  } catch (error) {
    addMessage(`Ingestion failed: ${error.message}`);
  } finally {
    button.disabled = false;
    uploadForm.reset();
  }
});

queryForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const input = document.querySelector("#question");
  const question = input.value.trim();
  if (!question) return;

  addMessage(question, "user");
  input.value = "";
  const button = queryForm.querySelector("button");
  button.disabled = true;

  try {
    const response = await fetch("/query", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question }),
    });
    if (!response.ok) throw new Error(await response.text());
    const data = await response.json();
    addMessage(data.answer, "assistant", data.sources);
  } catch (error) {
    addMessage(`Query failed: ${error.message}`);
  } finally {
    button.disabled = false;
    input.focus();
  }
});

refreshDocuments();
