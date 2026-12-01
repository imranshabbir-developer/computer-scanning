function escapeHtml(value) {
  return String(value ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

async function api(path, options = {}) {
  const res = await fetch(path, {
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    ...options,
  });
  if (!res.ok) {
    let detail = "Request failed";
    try {
      const body = await res.json();
      detail = body.detail || JSON.stringify(body);
    } catch (_) {}
    throw new Error(typeof detail === "string" ? detail : JSON.stringify(detail));
  }
  if (res.status === 204) return null;
  return res.json();
}

function el(html) {
  const t = document.createElement("template");
  t.innerHTML = html.trim();
  return t.content.firstChild;
}

function statusClass(status) {
  if (!status) return "";
  if (["completed", "ok", "validated", "findings", "scanned"].includes(status)) return "ok";
  if (["queued", "running", "candidate", "completed_with_errors"].includes(status)) return "warn";
  return "bad";
}

function modalGlyphType(type) {
  if (type === "success") return "success";
  if (type === "error") return "error";
  if (type === "warning" || type === "confirm") return "warning";
  if (type === "help") return "help";
  return "info";
}

function showModal({
  title = "Message",
  message = "",
  type = "info",
  confirmLabel = "OK",
  cancelLabel = "Cancel",
  showCancel = false,
} = {}) {
  return new Promise((resolve) => {
    const root = document.getElementById("appModal");
    const windowEl = root.querySelector(".modal-window");
    const titleEl = document.getElementById("modalTitle");
    const messageEl = document.getElementById("modalMessage");
    const glyphEl = document.getElementById("modalGlyph");
    const okBtn = document.getElementById("modalOkBtn");
    const cancelBtn = document.getElementById("modalCancelBtn");
    const closeBtn = document.getElementById("modalCloseBtn");

    windowEl.classList.remove("info", "success", "error", "confirm", "warning", "help");
    windowEl.classList.add(type);
    glyphEl.className = `modal-glyph ${modalGlyphType(type)}`;
    titleEl.textContent = title;
    messageEl.textContent = message;
    okBtn.textContent = confirmLabel;
    cancelBtn.textContent = cancelLabel;
    cancelBtn.classList.toggle("hidden", !showCancel);
    root.classList.remove("hidden");
    okBtn.focus();

    const finish = (value) => {
      root.classList.add("hidden");
      okBtn.onclick = null;
      cancelBtn.onclick = null;
      closeBtn.onclick = null;
      root.querySelector(".modal-backdrop").onclick = null;
      document.removeEventListener("keydown", onKey);
      resolve(value);
    };

    const onKey = (event) => {
      if (event.key === "Escape") finish(false);
      if (event.key === "Enter") finish(true);
    };

    okBtn.onclick = () => finish(true);
    cancelBtn.onclick = () => finish(false);
    closeBtn.onclick = () => finish(false);
    root.querySelector(".modal-backdrop").onclick = () => finish(false);
    document.addEventListener("keydown", onKey);
  });
}

function showAlert(message, title = "Message", type = "info") {
  return showModal({
    title,
    message,
    type,
    confirmLabel: "OK",
    showCancel: false,
  });
}

function showConfirm(message, title = "Confirm", type = "warning") {
  return showModal({
    title,
    message,
    type,
    confirmLabel: "Yes",
    cancelLabel: "No",
    showCancel: true,
  });
}

async function loadSummary() {
  const s = await api("/dashboard/summary");
  const cards = [
    ["Sources", s.total_sources],
    ["Files discovered", s.total_files_discovered],
    ["Files scanned", s.total_files_scanned],
    ["Files with findings", s.files_with_sensitive_findings],
    ["PAN detections", s.pan_candidates],
    ["Aadhaar detections", s.aadhaar_candidates],
    ["Scan errors", s.scan_errors],
  ];
  document.getElementById("summaryCards").innerHTML = cards
    .map(
      ([label, value]) =>
        `<div class="metric"><div class="label">${escapeHtml(label)}</div><div class="value">${escapeHtml(value)}</div></div>`
    )
    .join("");
}

async function loadSources() {
  const rows = await api("/sources");
  const mount = document.getElementById("sourcesTable");
  if (!rows.length) {
    mount.innerHTML = `<p class="empty">No sources yet. Register an authorized folder path to begin.</p>`;
    return;
  }
  mount.innerHTML = "";
  const table = el(`<table>
    <thead><tr><th>ID</th><th>Name</th><th>Type</th><th>Root</th><th>Actions</th></tr></thead>
    <tbody></tbody>
  </table>`);
  const tbody = table.querySelector("tbody");
  for (const row of rows) {
    const root = row.connection_config.root_path || row.connection_config.remote_path || "—";
    const tr = el(`<tr>
      <td>${escapeHtml(row.id)}</td>
      <td>${escapeHtml(row.name)}</td>
      <td>${escapeHtml(row.source_type)}</td>
      <td class="path" title="${escapeHtml(root)}">${escapeHtml(root)}</td>
      <td class="actions"></td>
    </tr>`);
    const actions = tr.querySelector("td:last-child");
    const validateBtn = el(`<button class="btn small secondary" type="button">Validate</button>`);
    const scanBtn = el(`<button class="btn small primary" type="button">Scan</button>`);
    const incrBtn = el(`<button class="btn small secondary" type="button">Incremental</button>`);
    const delBtn = el(`<button class="btn small danger" type="button">Delete</button>`);

    validateBtn.onclick = async () => {
      try {
        const result = await api(`/sources/${row.id}/validate`, { method: "POST" });
        const details = result.ok
          ? `Validation succeeded.\n\n${result.message}${result.resolved_root ? `\nPath: ${result.resolved_root}` : ""}`
          : `Validation failed.\n\n${result.message}`;
        await showAlert(details, "Validate source", result.ok ? "success" : "error");
        await refreshAll();
      } catch (err) {
        await showAlert(err.message, "Validate source", "error");
      }
    };
    scanBtn.onclick = async () => {
      try {
        await api(`/sources/${row.id}/scans`, {
          method: "POST",
          body: JSON.stringify({ force_full: true }),
        });
        await showAlert(
          `Full scan queued for source "${row.name}".\nProgress appears in Scan jobs.`,
          "Scan started",
          "success"
        );
        await refreshAll();
      } catch (err) {
        await showAlert(err.message, "Scan failed", "error");
      }
    };
    incrBtn.onclick = async () => {
      try {
        await api(`/sources/${row.id}/scans`, {
          method: "POST",
          body: JSON.stringify({ force_full: false }),
        });
        await showAlert(
          `Incremental scan queued for source "${row.name}".\nUnchanged files will be skipped.`,
          "Incremental scan",
          "success"
        );
        await refreshAll();
      } catch (err) {
        await showAlert(err.message, "Scan failed", "error");
      }
    };
    delBtn.onclick = async () => {
      const ok = await showConfirm(
        `Are you sure you want to delete source "${row.name}" and its scan history?\n\nThis cannot be undone.`,
        "Delete source",
        "warning"
      );
      if (!ok) return;
      try {
        await api(`/sources/${row.id}`, { method: "DELETE" });
        await showAlert(`Source "${row.name}" was deleted.`, "Deleted", "success");
        await refreshAll();
      } catch (err) {
        await showAlert(err.message, "Delete failed", "error");
      }
    };
    actions.append(validateBtn, scanBtn, incrBtn, delBtn);
    tbody.append(tr);
  }
  mount.append(table);
}

const scansState = {
  all: [],
  page: 1,
  pageSize: 5,
};

function renderScansPage() {
  const mount = document.getElementById("scansTable");
  const pager = document.getElementById("scansPagination");
  const rows = scansState.all;
  const total = rows.length;
  const pageSize = scansState.pageSize;
  const totalPages = Math.max(1, Math.ceil(total / pageSize) || 1);
  if (scansState.page > totalPages) scansState.page = totalPages;
  if (scansState.page < 1) scansState.page = 1;

  if (!total) {
    mount.innerHTML = `<p class="empty">No scans yet. Click Scan on a source.</p>`;
    pager.innerHTML = "";
    return;
  }

  const start = (scansState.page - 1) * pageSize;
  const pageRows = rows.slice(start, start + pageSize);
  mount.innerHTML = `<table class="full-width">
    <thead><tr><th>ID</th><th>Source</th><th>Status</th><th>Discovered</th><th>Scanned</th><th>Skipped</th><th>Failed</th><th>PAN</th><th>Aadhaar</th></tr></thead>
    <tbody>
      ${pageRows
        .map(
          (r) => `<tr>
        <td>${escapeHtml(r.id)}</td>
        <td>${escapeHtml(r.source_id)}</td>
        <td class="status ${statusClass(r.status)}">${escapeHtml(r.status)}</td>
        <td>${escapeHtml(r.files_discovered)}</td>
        <td>${escapeHtml(r.files_scanned)}</td>
        <td>${escapeHtml(r.files_skipped)}</td>
        <td>${escapeHtml(r.files_failed)}</td>
        <td>${escapeHtml(r.pan_detections)}</td>
        <td>${escapeHtml(r.aadhaar_detections)}</td>
      </tr>`
        )
        .join("")}
    </tbody>
  </table>`;

  const startRecord = (scansState.page - 1) * pageSize + 1;
  const endRecord = Math.min(scansState.page * pageSize, total);
  const page = scansState.page;
  let buttons = "";
  const windowStart = Math.max(1, page - 2);
  const windowEnd = Math.min(totalPages, windowStart + 4);
  for (let p = windowStart; p <= windowEnd; p += 1) {
    buttons += `<button type="button" class="btn secondary ${p === page ? "active" : ""}" data-page="${p}">${p}</button>`;
  }
  pager.innerHTML = `
    <span class="pager-info">${escapeHtml(startRecord)}–${escapeHtml(endRecord)} of ${escapeHtml(total)}</span>
    <button type="button" class="btn secondary" data-page="prev" ${page <= 1 ? "disabled" : ""}>Prev</button>
    ${buttons}
    <button type="button" class="btn secondary" data-page="next" ${page >= totalPages ? "disabled" : ""}>Next</button>
  `;
  pager.querySelectorAll("button[data-page]").forEach((btn) => {
    btn.onclick = () => {
      const value = btn.getAttribute("data-page");
      if (value === "prev") scansState.page = Math.max(1, scansState.page - 1);
      else if (value === "next") scansState.page = Math.min(totalPages, scansState.page + 1);
      else scansState.page = Number(value);
      renderScansPage();
    };
  });
}

async function loadScans() {
  scansState.all = await api("/scans");
  renderScansPage();
}

const findingsState = {
  all: [],
  page: 1,
  pageSize: 10,
  q: "",
  type: "",
  validation: "",
  source: "",
  wired: false,
};

async function fetchAllFindings() {
  const pageSize = 500;
  let offset = 0;
  const all = [];
  while (true) {
    const batch = await api(`/findings?limit=${pageSize}&offset=${offset}`);
    all.push(...batch);
    if (batch.length < pageSize) break;
    offset += pageSize;
  }
  return all;
}

function findingsHaystack(row) {
  return [
    row.source_name,
    row.file_name,
    row.file_path,
    row.detector_type,
    row.validation_status,
    row.masked_evidence,
    row.match_count,
    row.scan_job_id,
  ]
    .map((v) => String(v ?? "").toLowerCase())
    .join(" ");
}

function getFilteredFindings() {
  const q = findingsState.q.trim().toLowerCase();
  return findingsState.all.filter((row) => {
    if (findingsState.type && row.detector_type !== findingsState.type) return false;
    if (findingsState.validation && row.validation_status !== findingsState.validation) return false;
    if (findingsState.source && (row.source_name || "") !== findingsState.source) return false;
    if (q && !findingsHaystack(row).includes(q)) return false;
    return true;
  });
}

function populateFindingsSourceFilter() {
  const select = document.getElementById("findingsSourceFilter");
  if (!select) return;
  const current = findingsState.source;
  const names = [...new Set(findingsState.all.map((r) => r.source_name).filter(Boolean))].sort();
  select.innerHTML =
    `<option value="">All sources</option>` +
    names.map((name) => `<option value="${escapeHtml(name)}">${escapeHtml(name)}</option>`).join("");
  select.value = names.includes(current) ? current : "";
  findingsState.source = select.value;
}

function renderFindingsPage() {
  const mount = document.getElementById("findingsTable");
  const pager = document.getElementById("findingsPagination");
  const filtered = getFilteredFindings();
  const total = filtered.length;
  const pageSize = findingsState.pageSize;
  const totalPages = Math.max(1, Math.ceil(total / pageSize) || 1);
  if (findingsState.page > totalPages) findingsState.page = totalPages;
  if (findingsState.page < 1) findingsState.page = 1;

  if (!findingsState.all.length) {
    mount.innerHTML = `<p class="empty">No findings yet. Findings appear only after a scan detects PAN/Aadhaar candidates.</p>`;
    pager.innerHTML = "";
    return;
  }

  if (!total) {
    mount.innerHTML = `<p class="empty">No findings match the current search/filters.</p>`;
  } else {
    const start = (findingsState.page - 1) * pageSize;
    const pageRows = filtered.slice(start, start + pageSize);
    mount.innerHTML = `<table>
      <thead><tr><th>Source</th><th>File</th><th>Path</th><th>Type</th><th>Count</th><th>Validation</th><th>Masked evidence</th></tr></thead>
      <tbody>
        ${pageRows
          .map(
            (r) => `<tr>
          <td>${escapeHtml(r.source_name || "—")}</td>
          <td>${escapeHtml(r.file_name || "—")}</td>
          <td class="path" title="${escapeHtml(r.file_path || "")}">${escapeHtml(r.file_path || "—")}</td>
          <td>${escapeHtml(r.detector_type)}</td>
          <td>${escapeHtml(r.match_count)}</td>
          <td class="status ${statusClass(r.validation_status)}">${escapeHtml(r.validation_status)}</td>
          <td><code>${escapeHtml(r.masked_evidence || "—")}</code></td>
        </tr>`
          )
          .join("")}
      </tbody>
    </table>`;
  }

  const startRecord = total ? (findingsState.page - 1) * pageSize + 1 : 0;
  const endRecord = total ? Math.min(findingsState.page * pageSize, total) : 0;
  const page = findingsState.page;

  let buttons = "";
  const windowStart = Math.max(1, page - 2);
  const windowEnd = Math.min(totalPages, windowStart + 4);
  for (let p = windowStart; p <= windowEnd; p += 1) {
    buttons += `<button type="button" class="btn secondary ${p === page ? "active" : ""}" data-page="${p}">${p}</button>`;
  }

  pager.innerHTML = `
    <span class="pager-info">${escapeHtml(startRecord)}–${escapeHtml(endRecord)} of ${escapeHtml(total)}</span>
    <button type="button" class="btn secondary" data-page="prev" ${page <= 1 ? "disabled" : ""}>Prev</button>
    ${buttons}
    <button type="button" class="btn secondary" data-page="next" ${page >= totalPages ? "disabled" : ""}>Next</button>
  `;

  pager.querySelectorAll("button[data-page]").forEach((btn) => {
    btn.onclick = () => {
      const value = btn.getAttribute("data-page");
      if (value === "prev") findingsState.page = Math.max(1, findingsState.page - 1);
      else if (value === "next") findingsState.page = Math.min(totalPages, findingsState.page + 1);
      else findingsState.page = Number(value);
      renderFindingsPage();
    };
  });
}

function wireFindingsToolbar() {
  if (findingsState.wired) return;
  const search = document.getElementById("findingsSearch");
  const typeFilter = document.getElementById("findingsTypeFilter");
  const validationFilter = document.getElementById("findingsValidationFilter");
  const sourceFilter = document.getElementById("findingsSourceFilter");
  if (!search || !typeFilter || !validationFilter || !sourceFilter) return;

  const apply = () => {
    findingsState.q = search.value || "";
    findingsState.type = typeFilter.value || "";
    findingsState.validation = validationFilter.value || "";
    findingsState.source = sourceFilter.value || "";
    findingsState.page = 1;
    renderFindingsPage();
  };

  search.addEventListener("input", apply);
  typeFilter.addEventListener("change", apply);
  validationFilter.addEventListener("change", apply);
  sourceFilter.addEventListener("change", apply);
  findingsState.wired = true;
}

async function loadFindings() {
  wireFindingsToolbar();
  findingsState.all = await fetchAllFindings();
  populateFindingsSourceFilter();
  renderFindingsPage();
}

async function refreshAll() {
  await Promise.all([loadSummary(), loadSources(), loadScans(), loadFindings()]);
}

document.getElementById("refreshBtn").onclick = () =>
  refreshAll().catch((e) => showAlert(e.message, "Refresh failed", "error"));

const typeSelect = document.querySelector('[name="source_type"]');
const remoteFields = document.getElementById("sftpFields");
const portInput = document.querySelector('[name="port"]');

function isRemoteSource(type) {
  return type === "sftp" || type === "ftp";
}

function syncRemoteFields() {
  const remote = isRemoteSource(typeSelect.value);
  remoteFields.classList.toggle("hidden", !remote);
  if (typeSelect.value === "ftp" && (!portInput.value || portInput.value === "22")) {
    portInput.value = "21";
  }
  if (typeSelect.value === "sftp" && (!portInput.value || portInput.value === "21")) {
    portInput.value = "22";
  }
}

typeSelect.addEventListener("change", syncRemoteFields);

document.getElementById("sourceForm").addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = event.target;
  const sourceType = form.source_type.value;
  const payload = {
    name: form.name.value.trim(),
    source_type: sourceType,
    connection_config: {},
  };
  if (isRemoteSource(sourceType)) {
    payload.connection_config = {
      host: form.host.value.trim(),
      port: Number(form.port.value || (sourceType === "ftp" ? 21 : 22)),
      username: form.username.value.trim(),
      password: form.password.value,
      remote_path: form.root_path.value.trim(),
    };
  } else {
    payload.connection_config = { root_path: form.root_path.value.trim() };
  }
  try {
    const created = await api("/sources", { method: "POST", body: JSON.stringify(payload) });
    form.reset();
    remoteFields.classList.add("hidden");
    portInput.value = "22";
    await refreshAll();
    const startScan = await showConfirm(
      `Source saved (#${created.id}).\n\nStart a full scan now?`,
      "Source saved",
      "help"
    );
    if (startScan) {
      await api(`/sources/${created.id}/scans`, {
        method: "POST",
        body: JSON.stringify({ force_full: true }),
      });
      await showAlert("Full scan queued. Check Scan jobs for progress.", "Scan started", "success");
      await refreshAll();
    }
  } catch (err) {
    await showAlert(err.message, "Save source failed", "error");
  }
});

refreshAll().catch((e) => console.error(e));
setInterval(() => refreshAll().catch(() => {}), 4000);
