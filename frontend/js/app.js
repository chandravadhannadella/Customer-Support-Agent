const state = {
  customers: [],
  tickets: [],
  selectedCustomerId: null,
  customerLoadSequence: 0,
  memoryLoadSequence: 0,
  memoryItems: [],
  memoryReturnedCount: 0,
  memoryExpanded: false,
  ticketSubmitting: false,
  currentUser: null,
  avatars: [],
  avatarLoadError: null,
};

const elements = {
  profileControl: document.querySelector("#profile-control"),
  profileTrigger: document.querySelector("#profile-trigger"),
  profileMenu: document.querySelector("#profile-menu"),
  profileEmail: document.querySelector("#profile-email"),
  profileMenuError: document.querySelector("#profile-menu-error"),
  profileAvatar: document.querySelector("#profile-avatar"),
  profileInitials: document.querySelector("#profile-initials"),
  avatarDialog: document.querySelector("#avatar-dialog"),
  avatarForm: document.querySelector("#avatar-form"),
  avatarOptions: document.querySelector("#profile-avatar-options"),
  avatarMessage: document.querySelector("#profile-avatar-message"),
  avatarFormError: document.querySelector("#avatar-form-error"),
  customerCount: document.querySelector("#customer-count"),
  ticketCount: document.querySelector("#ticket-count"),
  breadcrumbCustomerName: document.querySelector("#breadcrumb-customer-name"),
  customerList: document.querySelector("#customer-list"),
  customerSearch: document.querySelector("#customer-search"),
  globalSearch: document.querySelector("#global-search"),
  emptyState: document.querySelector("#empty-state"),
  emptyHeading: document.querySelector("#empty-state h2"),
  emptyMessage: document.querySelector("#empty-state p"),
  detailLoading: document.querySelector("#detail-loading"),
  detailError: document.querySelector("#detail-error"),
  customerContent: document.querySelector("#customer-content"),
  customerProfile: document.querySelector("#customer-profile"),
  ticketList: document.querySelector("#ticket-list"),
  memorySyncNote: document.querySelector("#memory-sync-note"),
  memoryLoading: document.querySelector("#memory-loading"),
  memoryError: document.querySelector("#memory-error"),
  memoryEmpty: document.querySelector("#memory-empty"),
  memoryList: document.querySelector("#memory-list"),
  memoryCount: document.querySelector("#memory-count"),
  memoryToggle: document.querySelector("#memory-toggle"),
  refreshMemories: document.querySelector("#refresh-memories"),
  retryMemorySync: document.querySelector("#retry-memory-sync"),
  customerDialog: document.querySelector("#customer-dialog"),
  customerForm: document.querySelector("#customer-form"),
  customerFormError: document.querySelector("#customer-form-error"),
  ticketForm: document.querySelector("#ticket-form"),
  ticketFormError: document.querySelector("#ticket-form-error"),
  ticketCustomer: document.querySelector("#ticket-customer"),
  ticketCustomerHelp: document.querySelector("#ticket-customer-help"),
  ticketDialog: document.querySelector("#new-ticket-dialog"),
  savedTriageTicket: document.querySelector("#triage-ticket"),
  previewSavedTriage: document.querySelector("#preview-saved-triage"),
  savedTriageHelp: document.querySelector("#saved-triage-help"),
  savedTriagePanel: document.querySelector("#saved-triage-panel"),
  savedTriageLoading: document.querySelector("#saved-triage-loading"),
  savedTriageError: document.querySelector("#saved-triage-error"),
  savedTriageResult: document.querySelector("#saved-triage-result"),
  previewTriage: document.querySelector("#preview-triage"),
  triagePanel: document.querySelector("#triage-panel"),
  triageLoading: document.querySelector("#triage-loading"),
  triageError: document.querySelector("#triage-error"),
  triageResult: document.querySelector("#triage-result"),
  ticketDetailsDialog: document.querySelector("#ticket-dialog"),
  ticketDetailContent: document.querySelector("#ticket-detail-content"),
};

const statusLabels = {
  open: "Open",
  in_progress: "In progress",
  resolved: "Resolved",
};

const priorityLabels = {
  low: "Low",
  medium: "Medium",
  high: "High",
};

function escapeHtml(value = "") {
  return String(value).replace(/[&<>"']/g, (character) => ({
    "&": "&amp;",
    "<": "&lt;",
    ">": "&gt;",
    '"': "&quot;",
    "'": "&#39;",
  })[character]);
}

function initials(name = "") {
  return name
    .trim()
    .split(/\s+/)
    .slice(0, 2)
    .map((part) => part.charAt(0))
    .join("")
    .toUpperCase() || "?";
}

function formatDate(value) {
  if (!value) return "—";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "—";
  return new Intl.DateTimeFormat(undefined, {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(date);
}

async function apiRequest(path, options = {}) {
  return window.SupportDesk.apiRequest(path, options);
}

function showFormError(element, message = "") {
  element.textContent = message;
  element.hidden = !message;
}

function setButtonBusy(button, busy, busyText) {
  if (busy) {
    button.dataset.originalText = button.textContent;
    button.textContent = busyText;
    button.disabled = true;
  } else {
    button.textContent = button.dataset.originalText || button.textContent;
    button.disabled = false;
  }
}

function validAvatarUrl(value) {
  if (typeof value !== "string") return null;
  const url = new URL(value, window.location.origin);
  if (
    url.origin !== window.location.origin
    || !url.pathname.startsWith("/assets/profile-icons/")
  ) {
    return null;
  }
  return url.pathname;
}

function renderProfile(user) {
  state.currentUser = user;
  elements.profileControl.hidden = false;
  elements.profileEmail.textContent = user.email;
  elements.profileMenuError.hidden = true;
  const avatar = state.avatars.find(
    (item) => item.filename === user.avatar_filename
  );
  const avatarUrl = validAvatarUrl(avatar?.url);
  elements.profileAvatar.hidden = !avatarUrl;
  elements.profileInitials.hidden = Boolean(avatarUrl);
  elements.profileInitials.textContent = initials(user.email.split("@")[0]);
  if (avatarUrl) elements.profileAvatar.src = avatarUrl;
}

function renderProfileAvatarChoices(selectedFilename) {
  elements.avatarOptions.replaceChildren();
  const validAvatars = state.avatars
    .map((avatar) => ({ ...avatar, url: validAvatarUrl(avatar.url) }))
    .filter((avatar) => avatar.url);

  validAvatars.forEach((avatar, index) => {
    const label = document.createElement("label");
    label.className = "avatar-choice";
    const input = document.createElement("input");
    input.type = "radio";
    input.name = "avatar_filename";
    input.value = avatar.filename;
    input.required = index === 0;
    input.checked = avatar.filename === selectedFilename || (!selectedFilename && index === 0);
    const image = document.createElement("img");
    image.src = avatar.url;
    image.alt = "";
    image.width = 52;
    image.height = 52;
    const caption = document.createElement("span");
    caption.textContent = `Avatar ${index + 1}`;
    label.append(input, image, caption);
    elements.avatarOptions.append(label);
  });
  elements.avatarMessage.hidden = validAvatars.length > 0 && !state.avatarLoadError;
  elements.avatarMessage.textContent = state.avatarLoadError
    || "No PNG avatars are available. Add images to frontend/assets/profile-icons; your profile will use initials.";
  elements.avatarForm.querySelector('[type="submit"]').disabled = validAvatars.length === 0;
}

async function initializeProfile() {
  let user;
  try {
    const userResult = await apiRequest("/api/auth/me");
    user = userResult.user;
  } catch (error) {
    if (error.status === 401) {
      window.location.replace("/login");
      return false;
    }
    elements.profileControl.hidden = false;
    elements.profileMenuError.textContent = error.message;
    elements.profileMenuError.hidden = false;
    return true;
  }

  renderProfile(user);
  try {
    const avatarResult = await apiRequest("/api/auth/avatars");
    state.avatars = avatarResult.avatars;
    state.avatarLoadError = null;
    renderProfile(user);
  } catch (error) {
    state.avatarLoadError = error.message;
    elements.profileMenuError.textContent = error.message;
    elements.profileMenuError.hidden = false;
  }
  return true;
}

function openAvatarDialog() {
  closeProfileMenu();
  showFormError(elements.avatarFormError);
  renderProfileAvatarChoices(state.currentUser?.avatar_filename);
  elements.avatarDialog.showModal();
}

function closeProfileMenu() {
  elements.profileMenu.hidden = true;
  elements.profileTrigger.setAttribute("aria-expanded", "false");
}

async function checkServer() {
  try {
    const response = await fetch("/api/health", { cache: "no-store" });
    if (!response.ok) {
      console.warn(`Dashboard health check returned HTTP ${response.status}.`);
    }
  } catch {
    console.warn("Dashboard health check could not reach the Flask app.");
  }
}

function renderTicketCustomerOptions(preferredId = state.selectedCustomerId) {
  const selectedId = elements.ticketCustomer.value || preferredId;
  elements.ticketCustomer.innerHTML = `
    <option value="">Select a customer</option>
    ${state.customers.map((customer) => `
      <option value="${customer.id}">${escapeHtml(customer.name)} · ${escapeHtml(customer.company || customer.email)}</option>
    `).join("")}`;
  if (state.customers.some((customer) => String(customer.id) === String(selectedId))) {
    elements.ticketCustomer.value = String(selectedId);
  }
  elements.ticketCustomer.disabled = state.customers.length === 0;
  elements.ticketCustomerHelp.hidden = state.customers.length > 0;
}

function renderCustomers() {
  const query = elements.customerSearch.value.trim().toLowerCase();
  const filtered = state.customers.filter((customer) =>
    `${customer.name} ${customer.email} ${customer.company || ""}`
      .toLowerCase()
      .includes(query)
  );

  elements.customerCount.textContent = String(state.customers.length);
  if (state.customers.length === 0) {
    elements.customerList.innerHTML = `
      <p class="list-message">No customers yet. Add a customer to get started.</p>`;
    return;
  }
  if (filtered.length === 0) {
    elements.customerList.innerHTML = '<p class="list-message">No matching customers.</p>';
    return;
  }

  elements.customerList.innerHTML = filtered.map((customer) => `
    <button class="customer-item${customer.id === state.selectedCustomerId ? " is-selected" : ""}"
      type="button" data-customer-id="${customer.id}"
      aria-pressed="${customer.id === state.selectedCustomerId}">
      <span class="avatar" aria-hidden="true">${escapeHtml(initials(customer.name))}</span>
      <span class="customer-item-copy">
        <span class="customer-item-name">${escapeHtml(customer.name)}</span>
        <span class="customer-item-company">${escapeHtml(customer.company || customer.email)}</span>
      </span>
    </button>
  `).join("");
}

function renderBreadcrumb() {
  const selectedCustomer = state.customers.find(
    (customer) => customer.id === state.selectedCustomerId
  );
  elements.breadcrumbCustomerName.textContent = selectedCustomer?.name || "All customers";
}

function renderSavedTriageOptions() {
  const selectedTicketId = elements.savedTriageTicket.value;
  elements.savedTriageTicket.replaceChildren();
  const placeholder = document.createElement("option");
  placeholder.value = "";
  placeholder.textContent = state.selectedCustomerId === null
    ? "Select a customer first"
    : state.tickets.length
      ? "Select a saved ticket"
      : "No tickets available";
  elements.savedTriageTicket.append(placeholder);

  state.tickets.forEach((ticket) => {
    const option = document.createElement("option");
    option.value = String(ticket.id);
    option.textContent = `#${ticket.id} · ${ticket.subject}`;
    elements.savedTriageTicket.append(option);
  });

  if (state.tickets.some((ticket) => String(ticket.id) === selectedTicketId)) {
    elements.savedTriageTicket.value = selectedTicketId;
  }
  elements.savedTriageTicket.disabled = state.tickets.length === 0;
  elements.previewSavedTriage.disabled = state.tickets.length === 0
    || !elements.savedTriageTicket.value;
  elements.savedTriageHelp.textContent = state.tickets.length
    ? "Suggestions are advisory only; triage will not change ticket status or reply to a customer."
    : "A saved ticket is required to preview its customer context and similar history.";
}

async function loadCustomers(preferredId = state.selectedCustomerId) {
  const sequence = ++state.customerLoadSequence;
  elements.customerList.innerHTML = '<p class="loading-state">Loading customers…</p>';
  try {
    const result = await apiRequest("/api/customers");
    if (sequence !== state.customerLoadSequence) return;
    state.customers = result.customers;
    renderTicketCustomerOptions(preferredId);
    const selectedExists = state.customers.some((customer) => customer.id === preferredId);
    state.selectedCustomerId = selectedExists
      ? preferredId
      : state.customers[0]?.id ?? null;
    renderCustomers();
    renderBreadcrumb();

    if (state.selectedCustomerId === null) {
      state.tickets = [];
      elements.ticketCount.textContent = "0";
      elements.ticketList.innerHTML = '<p class="list-message">No tickets yet. Select or add a customer to get started.</p>';
      renderSavedTriageOptions();
      showEmptyState(
        "Add your first customer",
        "Create a customer profile to start recording support history.",
      );
    } else {
      await loadCustomer(state.selectedCustomerId);
    }
  } catch (error) {
    if (sequence !== state.customerLoadSequence) return;
    elements.customerCount.textContent = "—";
    elements.customerList.innerHTML = `
      <div class="list-error" role="alert">
        ${escapeHtml(error.message)}
        <button class="button button-secondary button-small" type="button" data-action="retry-customers">Retry</button>
      </div>`;
    state.customers = [];
    state.selectedCustomerId = null;
    state.tickets = [];
    elements.ticketCount.textContent = "—";
    elements.ticketList.innerHTML = '<p class="list-message">Tickets could not be loaded.</p>';
    renderBreadcrumb();
    renderSavedTriageOptions();
    showEmptyState(
      "Customer records unavailable",
      "Check that the application and database are available, then retry loading customers.",
    );
  }
}

function showEmptyState(title, message) {
  elements.emptyState.hidden = false;
  elements.emptyHeading.textContent = title;
  elements.emptyMessage.textContent = message;
  elements.detailLoading.hidden = true;
  elements.detailError.hidden = true;
  elements.customerContent.hidden = true;
}

function renderCustomer(customer) {
  elements.customerProfile.innerHTML = `
    <div class="profile-top">
      <span class="profile-avatar" aria-hidden="true">${escapeHtml(initials(customer.name))}</span>
      <div class="profile-title">
        <p class="eyebrow">CUSTOMER PROFILE</p>
        <h2>${escapeHtml(customer.name)}</h2>
        ${customer.company ? `<p class="profile-subtitle">${escapeHtml(customer.company)}</p>` : ""}
      </div>
    </div>
    <dl class="profile-meta">
      <div><dt>Email</dt><dd>${escapeHtml(customer.email)}</dd></div>
      <div><dt>Technical environment</dt><dd>${escapeHtml(customer.technical_environment || "Not provided")}</dd></div>
      <div><dt>Customer since</dt><dd>${escapeHtml(formatDate(customer.created_at))}</dd></div>
      <div><dt>Last updated</dt><dd>${escapeHtml(formatDate(customer.updated_at))}</dd></div>
    </dl>`;
}

function renderTickets(tickets) {
  state.tickets = tickets;
  elements.ticketCount.textContent = String(tickets.length);
  renderSavedTriageOptions();
  if (tickets.length === 0) {
    elements.ticketList.innerHTML = `
      <p class="list-message">No tickets for this customer yet. Create one to record the issue.</p>`;
    return;
  }

  elements.ticketList.innerHTML = tickets.map((ticket) => `
    <button class="ticket-item${ticket.status === "resolved" ? " is-resolved" : " is-active"}" type="button" data-ticket-id="${ticket.id}">
      <span>
        <span class="ticket-subject">${escapeHtml(ticket.subject)}</span>
        <span class="ticket-meta">#${ticket.id} · ${escapeHtml(formatDate(ticket.created_at))}</span>
      </span>
      <span class="ticket-badges">
        <span class="badge badge-status-${escapeHtml(ticket.status)}">${escapeHtml(statusLabels[ticket.status] || ticket.status)}</span>
        <span class="badge${ticket.priority === "high" ? " badge-priority-high" : ""}">${escapeHtml(priorityLabels[ticket.priority] || ticket.priority)} priority</span>
      </span>
    </button>
  `).join("");
}

async function loadCustomer(customerId) {
  const sequence = ++state.customerLoadSequence;
  state.selectedCustomerId = customerId;
  renderCustomers();
  renderBreadcrumb();
  elements.emptyState.hidden = true;
  elements.detailError.hidden = true;
  elements.customerContent.hidden = true;
  elements.detailLoading.hidden = false;
  elements.ticketCount.textContent = "…";
  elements.ticketList.innerHTML = '<p class="loading-state">Loading customer tickets…</p>';
  state.tickets = [];
  renderSavedTriageOptions();
  clearSavedTriage();

  try {
    const [customerResult, ticketResult] = await Promise.all([
      apiRequest(`/api/customers/${customerId}`),
      apiRequest(`/api/customers/${customerId}/tickets`),
    ]);
    if (sequence !== state.customerLoadSequence) return;
    renderCustomer(customerResult.customer);
    renderTickets(ticketResult.tickets);
    elements.detailLoading.hidden = true;
    elements.customerContent.hidden = false;
    await loadMemories(customerId);
  } catch (error) {
    if (sequence !== state.customerLoadSequence) return;
    elements.detailLoading.hidden = true;
    elements.detailError.textContent = error.message;
    elements.detailError.hidden = false;
    elements.ticketCount.textContent = "—";
    elements.ticketList.innerHTML = `<p class="error-state" role="alert">${escapeHtml(error.message)}</p>`;
    state.tickets = [];
    renderSavedTriageOptions();
  }
}

function renderMemories(memories) {
  const seen = new Set();
  state.memoryItems = memories.filter((memory) => {
    const textKey = String(memory.text || "").trim().replace(/\s+/g, " ");
    if (!textKey || seen.has(textKey)) return false;
    seen.add(textKey);
    return true;
  });
  state.memoryExpanded = false;
  const visibleMemories = state.memoryItems.slice(0, 7);
  elements.memoryList.innerHTML = visibleMemories.map((memory) => {
    const ticketMatch = memory.document_id?.match(/^support-ticket-(\d+)$/);
    const source = ticketMatch ? `Ticket #${ticketMatch[1]}` : memory.context || "Customer memory";
    return `
      <article class="memory-card">
        <p>${escapeHtml(memory.text)}</p>
        <div class="memory-meta">
          <span>Hindsight memory · ${escapeHtml(memory.type || "memory")}</span>
          <span>${escapeHtml(source)}</span>
        </div>
      </article>`;
  }).join("");
  elements.memoryCount.textContent = `${state.memoryReturnedCount} ${state.memoryReturnedCount === 1 ? "result" : "results"} returned`;
  elements.memoryToggle.hidden = state.memoryItems.length <= 7;
  elements.memoryToggle.textContent = state.memoryItems.length > 7 ? "View more" : "Show less";
}

async function loadMemories(customerId = state.selectedCustomerId) {
  if (customerId === null) return;
  const sequence = ++state.memoryLoadSequence;
  elements.memoryLoading.hidden = false;
  elements.memoryError.hidden = true;
  elements.memoryEmpty.hidden = true;
  elements.memorySyncNote.hidden = true;
  elements.memoryCount.textContent = "";
  elements.memoryToggle.hidden = true;
  elements.memoryList.replaceChildren();
  elements.refreshMemories.disabled = true;

  try {
    const result = await apiRequest(`/api/customers/${customerId}/memories`);
    if (sequence !== state.memoryLoadSequence || customerId !== state.selectedCustomerId) return;

    state.memoryReturnedCount = result.memories.length;
    renderMemories(result.memories);
    elements.memoryEmpty.hidden = state.memoryItems.length > 0;
    const sync = result.memory_sync;
    const queued = sync.pending + sync.failed;
    elements.retryMemorySync.disabled = queued === 0;
    if (queued > 0) {
      elements.memorySyncNote.textContent =
        `${sync.pending} pending and ${sync.failed} failed ticket memory write(s). Retry is safe.`;
      elements.memorySyncNote.hidden = false;
    }
  } catch (error) {
    if (sequence !== state.memoryLoadSequence || customerId !== state.selectedCustomerId) return;
    elements.memoryCount.textContent = "";
    elements.memoryToggle.hidden = true;
    elements.memoryError.textContent = error.message;
    elements.memoryError.hidden = false;
    elements.retryMemorySync.disabled = false;
  } finally {
    if (sequence === state.memoryLoadSequence) {
      elements.memoryLoading.hidden = true;
      elements.refreshMemories.disabled = false;
    }
  }
}

async function retryMemories() {
  const customerId = state.selectedCustomerId;
  if (customerId === null) return;

  const button = elements.retryMemorySync;
  const originalText = button.textContent;
  button.disabled = true;
  button.textContent = "Retrying…";
  elements.memoryError.hidden = true;
  elements.memorySyncNote.hidden = true;
  try {
    const result = await apiRequest(`/api/customers/${customerId}/memories/retry`, {
      method: "POST",
    });
    await loadMemories(customerId);
    if (customerId === state.selectedCustomerId) {
      const { attempted, synced, failed } = result.memory_sync;
      let message = attempted
        ? `Retry complete: ${synced} synced, ${failed} still failed.`
        : "There are no pending ticket memory writes to retry.";
      const firstFailure = result.memory_sync.results.find(
        (item) => item.status === "failed"
      );
      if (firstFailure) {
        message += ` Ticket #${firstFailure.ticket_id} [${firstFailure.error_code || "hindsight_error"}]: ${firstFailure.message}`;
      }
      if (!elements.memoryError.hidden) {
        message += " Sync status was refreshed, but memory recall failed; see the error above.";
      }
      elements.memorySyncNote.textContent = message;
      elements.memorySyncNote.hidden = false;
    }
  } catch (error) {
    if (customerId === state.selectedCustomerId) {
      button.disabled = false;
      elements.memoryError.textContent = error.message;
      elements.memoryError.hidden = false;
    }
  } finally {
    button.textContent = originalText;
  }
}

function renderTicketDetails(ticket) {
  const fields = [
    ["Issue description", ticket.issue_description],
    ["Product or service", ticket.product_or_service],
    ["Environment details", ticket.environment_details],
    ["Troubleshooting steps attempted", ticket.troubleshooting_steps],
    ["Resolution or outcome", ticket.resolution],
    ["Created", formatDate(ticket.created_at)],
    ["Last updated", formatDate(ticket.updated_at)],
  ];

  elements.ticketDetailContent.innerHTML = `
    <p class="ticket-detail-subtitle">
      #${escapeHtml(ticket.id)} · ${escapeHtml(statusLabels[ticket.status] || ticket.status)}
      · ${escapeHtml(priorityLabels[ticket.priority] || ticket.priority)} priority
    </p>
    <dl class="ticket-detail-grid">
      ${fields.map(([label, value]) => `
        <div class="ticket-detail-field">
          <dt>${escapeHtml(label)}</dt>
          <dd>${escapeHtml(value || "Not provided")}</dd>
        </div>
      `).join("")}
    </dl>`;
}

function renderTriageList(items, emptyMessage) {
  if (!items.length) return `<p class="triage-empty">${escapeHtml(emptyMessage)}</p>`;
  return `<ul>${items.map((item) => `<li>${escapeHtml(item)}</li>`).join("")}</ul>`;
}

function renderTriageResult(triage, target = elements.triageResult) {
  const memories = triage.customer_context.memories;
  const memoryContent = memories.length
    ? memories.map((memory) => `
      <article class="triage-memory">
        <p>${escapeHtml(memory.text)}</p>
        <span>${escapeHtml(memory.document_id || memory.type)}</span>
      </article>`).join("")
    : '<p class="triage-empty">No matching customer memories were returned.</p>';

  const similarTickets = triage.similar_tickets.length
    ? triage.similar_tickets.map((ticket) => `
      <article class="triage-ticket">
        <h4>Ticket #${escapeHtml(ticket.id)} · ${escapeHtml(ticket.subject)}</h4>
        <p><strong>Status:</strong> ${escapeHtml(statusLabels[ticket.status] || ticket.status)}</p>
        <p><strong>Recorded environment:</strong> ${escapeHtml(ticket.environment || "Not recorded")}</p>
        <p><strong>Troubleshooting:</strong> ${escapeHtml(ticket.troubleshooting_steps || "Not recorded")}</p>
        <p><strong>Outcome:</strong> ${escapeHtml(ticket.outcome || "Not recorded")}</p>
      </article>`).join("")
    : '<p class="triage-empty">No similar past tickets were identified.</p>';

  const priorAttempts = triage.troubleshooting.from_similar_tickets.map(
    (attempt) => `Ticket #${attempt.ticket_id}: ${attempt.steps}`
  );
  const attempted = [
    ...triage.troubleshooting.for_this_issue.map((step) => `This issue: ${step}`),
    ...priorAttempts,
  ];
  const references = triage.references.map((reference) => reference.label);

  target.innerHTML = `
    <header class="triage-result-heading">
      <div>
        <p class="eyebrow">RULE-BASED · ADVISORY ONLY</p>
        <h3>Triage preview</h3>
      </div>
      <span class="triage-mode">No ticket created</span>
    </header>
    <section class="triage-card">
      <h4>Issue summary</h4>
      <p>${escapeHtml(triage.summary)}</p>
    </section>
    <section class="triage-card">
      <h4>Recorded customer context</h4>
      <p><strong>Environment:</strong> ${escapeHtml(triage.customer_context.environment || "Not recorded")}</p>
      <div class="triage-memory-list">${memoryContent}</div>
    </section>
    <section class="triage-card">
      <h4>Similar past tickets</h4>
      <div class="triage-ticket-list">${similarTickets}</div>
    </section>
    <section class="triage-card">
      <h4>Troubleshooting already recorded</h4>
      ${renderTriageList(attempted, "No troubleshooting steps were provided or found in similar tickets.")}
    </section>
    <section class="triage-card triage-suggestions">
      <h4>Suggested next steps</h4>
      ${renderTriageList(triage.suggested_next_steps, "No suggestions available.")}
    </section>
    <section class="triage-card">
      <h4>Questions to ask</h4>
      ${renderTriageList(triage.questions, "No additional questions identified.")}
    </section>
    <section class="triage-card triage-uncertainty">
      <h4>Limits and uncertainty</h4>
      ${renderTriageList(triage.uncertainty, "No additional uncertainty recorded.")}
    </section>
    <p class="triage-references"><strong>References:</strong>
      ${escapeHtml(references.length ? references.join(", ") : "No ticket or memory references.")}
    </p>`;
}

function clearTriageResult() {
  elements.triagePanel.hidden = true;
  elements.triageLoading.hidden = true;
  elements.triageError.hidden = true;
  elements.triageResult.hidden = true;
  elements.triageResult.replaceChildren();
}

function clearSavedTriage() {
  elements.savedTriagePanel.hidden = true;
  elements.savedTriageLoading.hidden = true;
  elements.savedTriageError.hidden = true;
  elements.savedTriageResult.hidden = true;
  elements.savedTriageResult.replaceChildren();
}

async function previewTriage() {
  const customerId = Number(elements.ticketCustomer.value);
  if (!customerId) {
    elements.ticketCustomer.reportValidity();
    return;
  }

  elements.triagePanel.hidden = false;
  elements.triageLoading.hidden = false;
  elements.triageError.hidden = true;
  elements.triageResult.hidden = true;
  elements.triageResult.replaceChildren();
  setButtonBusy(elements.previewTriage, true, "Reviewing…");
  try {
    const {
      ticket_customer: _customerField,
      status: _status,
      resolution: _resolution,
      ...triageValues
    } = formValues(elements.ticketForm);
    const result = await apiRequest("/api/triage", {
      method: "POST",
      body: JSON.stringify({
        ...triageValues,
        customer_id: customerId,
      }),
    });
    if (String(customerId) !== elements.ticketCustomer.value) return;
    renderTriageResult(result.triage);
    elements.triageResult.hidden = false;
  } catch (error) {
    if (String(customerId) !== elements.ticketCustomer.value) return;
    elements.triageError.textContent = error.message;
    elements.triageError.hidden = false;
  } finally {
    setButtonBusy(elements.previewTriage, false);
    if (String(customerId) === elements.ticketCustomer.value) {
      elements.triageLoading.hidden = true;
    }
  }
}

async function previewSavedTriage() {
  const customerId = state.selectedCustomerId;
  const ticketId = Number(elements.savedTriageTicket.value);
  const ticket = state.tickets.find((item) => item.id === ticketId);
  if (customerId === null || !ticket) {
    elements.savedTriageTicket.reportValidity();
    return;
  }

  elements.savedTriagePanel.hidden = false;
  elements.savedTriageLoading.hidden = false;
  elements.savedTriageError.hidden = true;
  elements.savedTriageResult.hidden = true;
  elements.savedTriageResult.replaceChildren();
  setButtonBusy(elements.previewSavedTriage, true, "Reviewing…");
  try {
    const result = await apiRequest("/api/triage", {
      method: "POST",
      body: JSON.stringify({
        customer_id: customerId,
        subject: ticket.subject,
        issue_description: ticket.issue_description,
        product_or_service: ticket.product_or_service || "",
        environment_details: ticket.environment_details || "",
        troubleshooting_steps: ticket.troubleshooting_steps || "",
      }),
    });
    if (
      customerId !== state.selectedCustomerId
      || ticketId !== Number(elements.savedTriageTicket.value)
    ) return;
    renderTriageResult(result.triage, elements.savedTriageResult);
    elements.savedTriageResult.hidden = false;
  } catch (error) {
    if (
      customerId !== state.selectedCustomerId
      || ticketId !== Number(elements.savedTriageTicket.value)
    ) return;
    elements.savedTriageError.textContent = error.message;
    elements.savedTriageError.hidden = false;
  } finally {
    setButtonBusy(elements.previewSavedTriage, false);
    renderSavedTriageOptions();
    if (
      customerId === state.selectedCustomerId
      && ticketId === Number(elements.savedTriageTicket.value)
    ) {
      elements.savedTriageLoading.hidden = true;
    }
  }
}

async function showTicket(ticketId) {
  elements.ticketDetailContent.innerHTML = '<p class="loading-state">Loading ticket…</p>';
  elements.ticketDetailsDialog.showModal();
  try {
    const result = await apiRequest(`/api/tickets/${ticketId}`);
    document.querySelector("#ticket-dialog-title").textContent = result.ticket.subject;
    renderTicketDetails(result.ticket);
  } catch (error) {
    elements.ticketDetailContent.innerHTML = `<p class="error-state" role="alert">${escapeHtml(error.message)}</p>`;
  }
}

function formValues(form) {
  return Object.fromEntries(
    [...new FormData(form)].map(([key, value]) => [key, value.trim()])
  );
}

document.querySelector("#open-customer-dialog").addEventListener("click", () => {
  showFormError(elements.customerFormError);
  elements.customerDialog.showModal();
});

document.querySelector("#empty-add-customer").addEventListener("click", () => {
  showFormError(elements.customerFormError);
  elements.customerDialog.showModal();
});

document.querySelector("#close-customer-dialog").addEventListener("click", () => {
  elements.customerDialog.close();
});

document.querySelector("#cancel-customer-dialog").addEventListener("click", () => {
  elements.customerDialog.close();
});

elements.customerForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  showFormError(elements.customerFormError);
  const submitButton = elements.customerForm.querySelector('[type="submit"]');
  setButtonBusy(submitButton, true, "Saving…");
  try {
    const result = await apiRequest("/api/customers", {
      method: "POST",
      body: JSON.stringify(formValues(elements.customerForm)),
    });
    elements.customerForm.reset();
    elements.customerDialog.close();
    await loadCustomers(result.customer.id);
  } catch (error) {
    showFormError(elements.customerFormError, error.message);
  } finally {
    setButtonBusy(submitButton, false);
  }
});

elements.customerSearch.addEventListener("input", () => {
  elements.globalSearch.value = elements.customerSearch.value;
  renderCustomers();
});
elements.globalSearch.addEventListener("input", () => {
  elements.customerSearch.value = elements.globalSearch.value;
  renderCustomers();
});

elements.customerList.addEventListener("click", (event) => {
  const retryButton = event.target.closest('[data-action="retry-customers"]');
  if (retryButton) {
    loadCustomers(null);
    return;
  }
  const customerButton = event.target.closest("[data-customer-id]");
  if (customerButton) {
    loadCustomer(Number(customerButton.dataset.customerId));
  }
});

function openTicketDialog() {
  showFormError(elements.ticketFormError);
  clearTriageResult();
  elements.ticketForm.reset();
  renderTicketCustomerOptions(state.selectedCustomerId);
  elements.ticketDialog.showModal();
  if (state.selectedCustomerId !== null) {
    elements.ticketForm.querySelector('[name="subject"]').focus({ preventScroll: true });
  } else {
    elements.ticketCustomer.focus({ preventScroll: true });
  }
}

document.querySelector("#open-ticket-dialog").addEventListener("click", openTicketDialog);
document.querySelector("#open-ticket-form").addEventListener("click", openTicketDialog);
elements.ticketCustomer.addEventListener("change", clearTriageResult);
elements.savedTriageTicket.addEventListener("change", () => {
  elements.previewSavedTriage.disabled = !elements.savedTriageTicket.value;
  clearSavedTriage();
});
elements.previewSavedTriage.addEventListener("click", previewSavedTriage);
document.querySelector("#ticket-add-customer").addEventListener("click", () => {
  showFormError(elements.customerFormError);
  elements.customerDialog.showModal();
});

elements.refreshMemories.addEventListener("click", () => {
  loadMemories();
});

elements.retryMemorySync.addEventListener("click", retryMemories);

function closeTicketForm(reset = true, force = false) {
  if (state.ticketSubmitting && !force) return;
  if (reset) elements.ticketForm.reset();
  elements.ticketDialog.close();
  clearTriageResult();
  showFormError(elements.ticketFormError);
}

document.querySelector("#close-ticket-form").addEventListener("click", closeTicketForm);
document.querySelector("#cancel-ticket-form").addEventListener("click", closeTicketForm);
elements.previewTriage.addEventListener("click", previewTriage);

elements.ticketForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  if (state.ticketSubmitting) return;
  showFormError(elements.ticketFormError);
  const submitButton = elements.ticketForm.querySelector('[type="submit"]');
  const customerId = Number(elements.ticketCustomer.value);
  if (!customerId) {
    elements.ticketCustomer.reportValidity();
    return;
  }
  state.ticketSubmitting = true;
  setButtonBusy(submitButton, true, "Creating…");
  document.querySelector("#close-ticket-form").disabled = true;
  document.querySelector("#cancel-ticket-form").disabled = true;
  try {
    const { ticket_customer: _customerField, ...ticketValues } = formValues(elements.ticketForm);
    const result = await apiRequest("/api/tickets", {
      method: "POST",
      body: JSON.stringify({
        ...ticketValues,
        customer_id: customerId,
      }),
    });
    closeTicketForm(true, true);
    await loadCustomer(customerId);
    if (customerId !== state.selectedCustomerId) return;

    const sync = result.memory_sync;
    elements.memorySyncNote.textContent =
      sync.status === "synced"
        ? `Ticket #${result.ticket.id} saved to MySQL and synced to Hindsight.`
        : `Ticket #${result.ticket.id} saved to MySQL, but Hindsight sync is ${sync.status}. ${
          sync.message || "Use Retry pending after checking Hindsight configuration."
        }`;
    elements.memorySyncNote.hidden = false;
  } catch (error) {
    showFormError(elements.ticketFormError, error.message);
  } finally {
    setButtonBusy(submitButton, false);
    state.ticketSubmitting = false;
    document.querySelector("#close-ticket-form").disabled = false;
    document.querySelector("#cancel-ticket-form").disabled = false;
  }
});

elements.ticketList.addEventListener("click", (event) => {
  const ticketButton = event.target.closest("[data-ticket-id]");
  if (ticketButton) {
    showTicket(Number(ticketButton.dataset.ticketId));
  }
});

document.querySelector("#close-ticket-dialog").addEventListener("click", () => {
  elements.ticketDetailsDialog.close();
});

elements.profileTrigger.addEventListener("click", () => {
  const isExpanded = elements.profileTrigger.getAttribute("aria-expanded") === "true";
  elements.profileTrigger.setAttribute("aria-expanded", String(!isExpanded));
  elements.profileMenu.hidden = isExpanded;
});

document.addEventListener("click", (event) => {
  if (!elements.profileControl.contains(event.target)) closeProfileMenu();
});

document.addEventListener("keydown", (event) => {
  if (event.key === "Escape" && !elements.profileMenu.hidden) {
    closeProfileMenu();
    elements.profileTrigger.focus();
  }
});

document.querySelector("#change-avatar").addEventListener("click", openAvatarDialog);
document.querySelector("#close-avatar-dialog").addEventListener("click", () => {
  elements.avatarDialog.close();
});
document.querySelector("#cancel-avatar-dialog").addEventListener("click", () => {
  elements.avatarDialog.close();
});

elements.avatarForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  showFormError(elements.avatarFormError);
  const submitButton = elements.avatarForm.querySelector('[type="submit"]');
  const avatarFilename = new FormData(elements.avatarForm).get("avatar_filename");
  if (typeof avatarFilename !== "string" || !avatarFilename) {
    showFormError(elements.avatarFormError, "Choose an available profile avatar.");
    return;
  }

  setButtonBusy(submitButton, true, "Saving…");
  try {
    const result = await apiRequest("/api/auth/avatar", {
      method: "PATCH",
      body: JSON.stringify({ avatar_filename: avatarFilename }),
    });
    renderProfile(result.user);
    elements.avatarDialog.close();
  } catch (error) {
    showFormError(elements.avatarFormError, error.message);
  } finally {
    setButtonBusy(submitButton, false);
  }
});

elements.avatarDialog.addEventListener("close", () => {
  elements.profileTrigger.focus();
});

document.querySelector("#log-out").addEventListener("click", async (event) => {
  const button = event.currentTarget;
  showFormError(elements.profileMenuError);
  setButtonBusy(button, true, "Signing out…");
  try {
    await apiRequest("/api/auth/logout", {
      method: "POST",
      body: JSON.stringify({}),
    });
    window.location.assign("/");
  } catch (error) {
    showFormError(elements.profileMenuError, error.message);
  } finally {
    setButtonBusy(button, false);
  }
});

elements.memoryToggle.addEventListener("click", () => {
  state.memoryExpanded = !state.memoryExpanded;
  const visibleMemories = state.memoryExpanded
    ? state.memoryItems
    : state.memoryItems.slice(0, 7);
  elements.memoryList.innerHTML = visibleMemories.map((memory) => {
    const ticketMatch = memory.document_id?.match(/^support-ticket-(\d+)$/);
    const source = ticketMatch ? `Ticket #${ticketMatch[1]}` : memory.context || "Customer memory";
    return `
      <article class="memory-card">
        <p>${escapeHtml(memory.text)}</p>
        <div class="memory-meta">
          <span>Hindsight memory · ${escapeHtml(memory.type || "memory")}</span>
          <span>${escapeHtml(source)}</span>
        </div>
      </article>`;
  }).join("");
  elements.memoryToggle.textContent = state.memoryExpanded ? "Show less" : "View more";
});

document.querySelector("#copyright-year").textContent = String(new Date().getFullYear());

for (const dialog of [
  elements.customerDialog,
  elements.ticketDialog,
  elements.ticketDetailsDialog,
  elements.avatarDialog,
]) {
  dialog.addEventListener("click", (event) => {
    if (event.target !== dialog) return;
    if (dialog === elements.ticketDialog && state.ticketSubmitting) return;
    dialog.close();
  });
}

elements.ticketDialog.addEventListener("close", () => {
  if (elements.ticketForm.querySelector('[type="submit"]').disabled) return;
  elements.ticketForm.reset();
  clearTriageResult();
  showFormError(elements.ticketFormError);
});

elements.ticketDialog.addEventListener("cancel", (event) => {
  if (state.ticketSubmitting) event.preventDefault();
});

checkServer();
setInterval(checkServer, 30000);
initializeProfile().then((ready) => {
  if (ready) loadCustomers(null);
});
