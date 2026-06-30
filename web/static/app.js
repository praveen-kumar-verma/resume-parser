const form = document.getElementById("upload-form");
const fileInput = document.getElementById("file-input");
const dropzone = document.getElementById("dropzone");
const fileInfo = document.getElementById("file-info");
const fileName = document.getElementById("file-name");
const clearFileButton = document.getElementById("clear-file");
const parseButton = document.getElementById("parse-button");
const statusPanel = document.getElementById("status-panel");
const statusMessage = document.getElementById("status-message");
const resultPanel = document.getElementById("result-panel");
const jsonPreview = document.getElementById("json-preview");
const downloadButton = document.getElementById("download-button");

let selectedFile = null;
let parsedPayload = null;
let downloadName = "resume_parsed.json";

function setStatus(message, type = "info") {
  statusPanel.classList.remove("hidden");
  statusMessage.textContent = message;
  statusMessage.className = `status-message ${type}`;
}

function clearStatus() {
  statusPanel.classList.add("hidden");
  statusMessage.textContent = "";
}

function resetResult() {
  parsedPayload = null;
  resultPanel.classList.add("hidden");
  jsonPreview.textContent = "";
}

function updateFileSelection(file) {
  selectedFile = file;
  resetResult();
  clearStatus();

  if (!file) {
    fileInfo.classList.add("hidden");
    fileName.textContent = "";
    parseButton.disabled = true;
    return;
  }

  fileInfo.classList.remove("hidden");
  fileName.textContent = file.name;
  parseButton.disabled = false;
}

function stripMeta(payload) {
  const copy = { ...payload };
  delete copy._meta;
  return copy;
}

fileInput.addEventListener("change", (event) => {
  const file = event.target.files[0] || null;
  updateFileSelection(file);
});

clearFileButton.addEventListener("click", () => {
  fileInput.value = "";
  updateFileSelection(null);
});

dropzone.addEventListener("dragover", (event) => {
  event.preventDefault();
  dropzone.classList.add("dragover");
});

dropzone.addEventListener("dragleave", () => {
  dropzone.classList.remove("dragover");
});

dropzone.addEventListener("drop", (event) => {
  event.preventDefault();
  dropzone.classList.remove("dragover");
  const file = event.dataTransfer.files[0] || null;
  updateFileSelection(file);
});

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  if (!selectedFile) {
    return;
  }

  parseButton.disabled = true;
  resetResult();
  setStatus("Parsing resume. First run may take a minute while models load.", "info");

  const body = new FormData();
  body.append("file", selectedFile);

  try {
    const response = await fetch("/api/parse", {
      method: "POST",
      body,
    });

    const payload = await response.json();
    if (!response.ok) {
      throw new Error(payload.detail || "Failed to parse resume.");
    }

    parsedPayload = stripMeta(payload);
    downloadName = payload._meta?.download_name || "resume_parsed.json";

    jsonPreview.textContent = JSON.stringify(parsedPayload, null, 2);
    resultPanel.classList.remove("hidden");
    setStatus("Resume parsed successfully. You can download the JSON below.", "success");
  } catch (error) {
    setStatus(error.message || "Unexpected error while parsing.", "error");
  } finally {
    parseButton.disabled = !selectedFile;
  }
});

downloadButton.addEventListener("click", () => {
  if (!parsedPayload) {
    return;
  }

  const blob = new Blob([JSON.stringify(parsedPayload, null, 2)], {
    type: "application/json",
  });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = downloadName;
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(url);
});
