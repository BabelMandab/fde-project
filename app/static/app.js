const $ = (id) => document.getElementById(id);
let apiKey = localStorage.getItem("relayops-api-key") || "";
$("apiKey").value = apiKey;
function headers() { return { "Content-Type": "application/json", "X-API-Key": apiKey }; }
async function api(path, options = {}) {
  const response = await fetch(path, { ...options, headers: { ...headers(), ...(options.headers || {}) } });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(data.detail || "Request failed");
  return data;
}
function escapeHtml(value) {
  return String(value ?? "").replace(/[&<>"']/g, (c) =>
    ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]
  );
}
async function refresh() {
  if (!apiKey) return;
  try {
    const pair = await Promise.all([api("/api/v1/dashboard"), api("/api/v1/workflow-runs")]);
    const dashboard = pair[0], runs = pair[1];
    $("connectionState").textContent = "Connected · " + dashboard.tenant;
    $("connectionState").style.color = "var(--cyan)";
    $("eventsTotal").textContent = dashboard.events_total;
    $("approvalsPending").textContent = dashboard.approvals_pending;
    $("workflowsCompleted").textContent = dashboard.workflows_completed;
    $("eventsPending").textContent = dashboard.events_pending;
    $("lastUpdated").textContent = "Updated " + new Date().toLocaleTimeString();
    $("eventRows").innerHTML = dashboard.events_recent.length ? dashboard.events_recent.map((event) =>
      "<tr><td>" + escapeHtml(event.external_event_id).slice(0, 24) + "</td><td>" +
      escapeHtml(event.event_type) + "</td><td><span class='status-pill " +
      (event.status === "processed" ? "processed" : "") + "'>" + escapeHtml(event.status) +
      "</span></td><td>" + new Date(event.received_at).toLocaleString() + "</td></tr>"
    ).join("") : "<tr><td colspan='4' class='empty'>No events received yet.</td></tr>";
    const pending = runs.items.filter((run) => run.status === "pending_approval");
    $("approvalList").innerHTML = pending.length ? pending.map((run) =>
      "<div class='approval'><div class='approval-top'><strong>" +
      escapeHtml(run.decision.category) + " · " + escapeHtml(run.decision.priority) +
      "</strong><span class='status'>Needs review</span></div><p>" +
      escapeHtml(run.decision.summary) + "<br>" + escapeHtml(run.decision.rationale) +
      "</p><div class='approval-actions'><small class='muted'>Action: " +
      escapeHtml(run.decision.recommended_action) + "</small><button class='approve' data-approve='" +
      escapeHtml(run.id) + "'>Approve demo action</button></div></div>"
    ).join("") : "<div class='empty'>No approvals waiting. New high-impact events will appear here.</div>";
    document.querySelectorAll("[data-approve]").forEach((button) => {
      button.addEventListener("click", async () => {
        button.disabled = true;
        try {
          await api("/api/v1/workflow-runs/" + button.dataset.approve + "/approve", {
            method: "POST", body: JSON.stringify({ note: "Approved from RelayOps console" })
          });
          await refresh();
        } catch (error) {
          $("eventFeedback").textContent = error.message;
          button.disabled = false;
        }
      });
    });
  } catch (error) {
    $("connectionState").textContent = "Connection error · " + error.message;
    $("connectionState").style.color = "var(--amber)";
  }
}
$("saveKey").addEventListener("click", async () => {
  apiKey = $("apiKey").value.trim();
  localStorage.setItem("relayops-api-key", apiKey);
  await refresh();
});
$("refresh").addEventListener("click", refresh);
$("eventForm").addEventListener("submit", async (event) => {
  event.preventDefault();
  const button = event.currentTarget.querySelector("button[type=submit]");
  button.disabled = true;
  $("eventFeedback").textContent = "Running event triage…";
  try {
    const result = await api("/api/v1/demo/events", {
      method: "POST",
      body: JSON.stringify({
        event_type: $("eventType").value,
        payload: { subject: $("subject").value, description: $("description").value }
      })
    });
    $("eventFeedback").textContent = "Triage complete · " + result.workflow.decision.category +
      " · " + result.workflow.decision.priority + " · " + result.workflow.status;
    await refresh();
  } catch (error) { $("eventFeedback").textContent = error.message; }
  finally { button.disabled = false; }
});
if (apiKey) refresh();
