(() => {
  const input = document.getElementById("claimFileInput");
  const dropzone = document.getElementById("uploadDropzone");
  const fileList = document.getElementById("selectedFile");
  const form = document.getElementById("claimUploadForm");
  const submitButton = document.getElementById("analyzeButton");
  const overlay = document.getElementById("uploadOverlay");
  if (!input || !dropzone || !fileList || !form || !submitButton || !overlay) return;

  const formatSize = (bytes) => {
    if (bytes < 1024 * 1024) return `${Math.max(1, Math.round(bytes / 1024))} KB`;
    return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
  };
  const iconForFile = (name) => {
    const extension = name.split(".").pop().toLowerCase();
    return extension === "pdf" ? "bi-file-earmark-pdf" : extension === "csv" ? "bi-filetype-csv" : "bi-file-earmark-image";
  };
  const renderFile = () => {
    const file = input.files[0];
    fileList.replaceChildren();
    submitButton.disabled = !file;
    if (!file) return;

    const chip = document.createElement("div");
    chip.className = "file-chip";
    const icon = document.createElement("span");
    icon.className = "file-chip-icon";
    const iconElement = document.createElement("i");
    iconElement.className = `bi ${iconForFile(file.name)}`;
    iconElement.setAttribute("aria-hidden", "true");
    icon.append(iconElement);
    const copy = document.createElement("span");
    copy.className = "file-chip-copy";
    const name = document.createElement("strong");
    name.textContent = file.name;
    const size = document.createElement("small");
    size.textContent = formatSize(file.size);
    copy.append(name, size);
    const remove = document.createElement("button");
    remove.type = "button";
    remove.className = "file-chip-remove";
    remove.setAttribute("aria-label", "Remove selected file");
    const removeIcon = document.createElement("i");
    removeIcon.className = "bi bi-x-lg";
    removeIcon.setAttribute("aria-hidden", "true");
    remove.append(removeIcon);
    remove.addEventListener("click", () => {
      input.value = "";
      renderFile();
      input.focus();
    });
    chip.append(icon, copy, remove);
    fileList.append(chip);
  };

  input.addEventListener("change", renderFile);
  ["dragenter", "dragover"].forEach((eventName) => {
    dropzone.addEventListener(eventName, (event) => {
      event.preventDefault();
      dropzone.classList.add("is-dragging");
    });
  });
  ["dragleave", "drop"].forEach((eventName) => {
    dropzone.addEventListener(eventName, (event) => {
      event.preventDefault();
      dropzone.classList.remove("is-dragging");
    });
  });
  dropzone.addEventListener("drop", (event) => {
    if (!event.dataTransfer.files.length) return;
    const transfer = new DataTransfer();
    transfer.items.add(event.dataTransfer.files[0]);
    input.files = transfer.files;
    input.dispatchEvent(new Event("change", { bubbles: true }));
  });
  form.addEventListener("submit", (event) => {
    if (!input.files.length) {
      event.preventDefault();
      input.setCustomValidity("Please choose at least one file.");
      input.reportValidity();
      input.setCustomValidity("");
      return;
    }
    overlay.classList.add("is-visible");
    overlay.setAttribute("aria-hidden", "false");
    submitButton.disabled = true;
    submitButton.setAttribute("aria-busy", "true");
  });
})();
