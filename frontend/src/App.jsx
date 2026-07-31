import { useEffect, useMemo, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { api } from "./api";

const statusOptions = ["new", "in_review", "blocked", "resolved"];
const severityOptions = ["low", "medium", "high", "critical"];

function toDateTimeInputValue(value) {
  if (!value) return "";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "";
  return date.toISOString().slice(0, 16);
}

function App() {
  const [events, setEvents] = useState([]);
  const [dashboard, setDashboard] = useState(null);
  const [sops, setSops] = useState([]);
  const [selectedEventId, setSelectedEventId] = useState(null);
  const [aiResult, setAiResult] = useState(null);
  const [aiInput, setAiInput] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const selectedEvent = useMemo(
    () => events.find((event) => event.id === selectedEventId) || events[0],
    [events, selectedEventId]
  );

  useEffect(() => {
    loadAll();
  }, []);

  async function loadAll() {
    setLoading(true);
    setError("");
    try {
      const [eventsData, dashboardData, sopData] = await Promise.all([
        api.getEvents(),
        api.getDashboard(),
        api.getSops(),
      ]);
      setEvents(eventsData);
      setDashboard(dashboardData);
      setSops(sopData);
      setSelectedEventId(eventsData[0]?.id || null);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  async function handleTriageChange(eventId, field, value) {
    try {
      await api.updateEvent(eventId, { [field]: value });
      await loadAll();
    } catch (err) {
      setError(err.message);
    }
  }

  async function handleAddNote(formData) {
    if (!selectedEvent) return;
    try {
      await api.addEventNote(selectedEvent.id, {
        author: formData.get("author") || "qa-analyst",
        outcome: formData.get("outcome") || "investigate",
        note: formData.get("note") || "",
      });
      await loadAll();
    } catch (err) {
      setError(err.message);
    }
  }

  async function handleAddReview(formData) {
    if (!selectedEvent) return;
    try {
      await api.addEventReview(selectedEvent.id, {
        reviewer: formData.get("reviewer") || "swqops-reviewer",
        decision: formData.get("decision") || "needs_followup",
        comments: formData.get("comments") || "",
      });
      await loadAll();
    } catch (err) {
      setError(err.message);
    }
  }

  async function handleCreateSop(formData) {
    try {
      await api.createSop({
        title: formData.get("title"),
        version: formData.get("version") || "v1.0",
        tags: String(formData.get("tags") || "")
          .split(",")
          .map((tag) => tag.trim())
          .filter(Boolean),
        content: formData.get("content"),
        owner: formData.get("owner") || "quality-team",
        active: true,
      });
      await loadAll();
    } catch (err) {
      setError(err.message);
    }
  }

  async function handleToggleSop(sop) {
    try {
      await api.updateSop(sop.id, { active: !sop.active });
      await loadAll();
    } catch (err) {
      setError(err.message);
    }
  }

  async function handleAiAssist() {
    try {
      const payload = selectedEvent
        ? { event_id: selectedEvent.id, free_text: aiInput }
        : { free_text: aiInput };
      const result = await api.askAi(payload);
      setAiResult(result);
    } catch (err) {
      setError(err.message);
    }
  }

  if (loading) {
    return <div className="center-panel">Loading AV Quality Ops Hub...</div>;
  }

  return (
    <div className="app-shell">
      <header className="hero">
        <div>
          <p className="eyebrow">Autonomous Driving SWQOps</p>
          <h1>AV Quality Ops Hub</h1>
          <p className="subtitle">
            Triage events faster, reduce false positives, and keep scenario validation and SOP execution aligned.
          </p>
        </div>
        <button className="refresh" onClick={loadAll}>Refresh Data</button>
      </header>

      {error ? <div className="error-box">{error}</div> : null}

      <section className="stats-grid">
        <StatCard label="Total Events" value={dashboard?.total_events ?? 0} />
        <StatCard label="Open Issues" value={dashboard?.open_issues ?? 0} />
        <StatCard label="Critical Open" value={dashboard?.critical_open_issues ?? 0} />
        <StatCard label="SLA Breached" value={dashboard?.sla_breached_open_issues ?? 0} />
        <StatCard label="False Positive %" value={`${dashboard?.false_positive_rate ?? 0}%`} />
        <StatCard label="Avg Turnaround" value={`${dashboard?.avg_turnaround_hours ?? 0}h`} />
      </section>

      <section className="panel-grid">
        <article className="panel chart-panel">
          <h2>Issue Trends</h2>
          <ResponsiveContainer width="100%" height={280}>
            <LineChart data={dashboard?.issue_trends || []}>
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.12)" />
              <XAxis dataKey="day" stroke="#d0d6ff" />
              <YAxis stroke="#d0d6ff" />
              <Tooltip />
              <Legend />
              <Line type="monotone" dataKey="low" stroke="#8bd3dd" strokeWidth={2} />
              <Line type="monotone" dataKey="medium" stroke="#f6bd60" strokeWidth={2} />
              <Line type="monotone" dataKey="high" stroke="#f28482" strokeWidth={2} />
              <Line type="monotone" dataKey="critical" stroke="#ef476f" strokeWidth={2} />
            </LineChart>
          </ResponsiveContainer>
        </article>

        <article className="panel chart-panel">
          <h2>Dataset Coverage by Scenario</h2>
          <ResponsiveContainer width="100%" height={280}>
            <BarChart data={dashboard?.coverage_by_scenario || []}>
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.12)" />
              <XAxis dataKey="scenario" stroke="#d0d6ff" />
              <YAxis stroke="#d0d6ff" />
              <Tooltip />
              <Bar dataKey="count" fill="#4cc9f0" radius={4} />
            </BarChart>
          </ResponsiveContainer>
        </article>

        <article className="panel chart-panel">
          <h2>Triage Status Distribution</h2>
          <div className="pie-chart-shell">
            <ResponsiveContainer width="100%" height={280}>
              <PieChart margin={{ top: 8, right: 16, bottom: 8, left: 16 }}>
                <Tooltip />
                <Legend verticalAlign="bottom" height={28} />
                <Pie
                  data={dashboard?.status_breakdown || []}
                  dataKey="count"
                  nameKey="status"
                  cx="50%"
                  cy="45%"
                  innerRadius={62}
                  outerRadius={108}
                  paddingAngle={2}
                  fill="#90e0ef"
                  label={false}
                />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </article>
      </section>

      <section className="panel">
        <h2>Issue Triage Board</h2>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Vehicle</th>
                <th>Scenario</th>
                <th>Source</th>
                <th>Vendor</th>
                <th>Team</th>
                <th>Severity</th>
                <th>Status</th>
                <th>SLA Due</th>
                <th>Owner</th>
                <th>Next Action</th>
              </tr>
            </thead>
            <tbody>
              {events.map((event) => (
                <tr
                  key={event.id}
                  className={selectedEvent?.id === event.id ? "active-row" : ""}
                  onClick={() => setSelectedEventId(event.id)}
                >
                  <td>{event.vehicle_id}</td>
                  <td>{event.scenario_type}</td>
                  <td>
                    <input
                      value={event.source_type || "fleet"}
                      onChange={(e) => handleTriageChange(event.id, "source_type", e.target.value)}
                    />
                  </td>
                  <td>
                    <input
                      value={event.vendor_name || "internal"}
                      onChange={(e) => handleTriageChange(event.id, "vendor_name", e.target.value)}
                    />
                  </td>
                  <td>
                    <input
                      value={event.assignee_team || "triage-ops"}
                      onChange={(e) => handleTriageChange(event.id, "assignee_team", e.target.value)}
                    />
                  </td>
                  <td>
                    <select
                      value={event.severity}
                      onChange={(e) => handleTriageChange(event.id, "severity", e.target.value)}
                    >
                      {severityOptions.map((option) => (
                        <option key={option} value={option}>
                          {option}
                        </option>
                      ))}
                    </select>
                  </td>
                  <td>
                    <select
                      value={event.triage_status}
                      onChange={(e) => handleTriageChange(event.id, "triage_status", e.target.value)}
                    >
                      {statusOptions.map((option) => (
                        <option key={option} value={option}>
                          {option}
                        </option>
                      ))}
                    </select>
                  </td>
                  <td>
                    <input
                      type="datetime-local"
                      value={toDateTimeInputValue(event.policy_due_at)}
                      onChange={(e) => handleTriageChange(event.id, "policy_due_at", e.target.value || null)}
                    />
                  </td>
                  <td>
                    <input
                      value={event.owner}
                      onChange={(e) => handleTriageChange(event.id, "owner", e.target.value)}
                    />
                  </td>
                  <td>
                    <input
                      value={event.next_action}
                      onChange={(e) => handleTriageChange(event.id, "next_action", e.target.value)}
                    />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      <section className="panel-grid review-grid">
        <article className="panel">
          <h2>Validation Notes</h2>
          <form
            className="inline-form"
            onSubmit={(e) => {
              e.preventDefault();
              handleAddNote(new FormData(e.currentTarget));
              e.currentTarget.reset();
            }}
          >
            <input name="author" placeholder="author" />
            <select name="outcome">
              <option value="investigate">investigate</option>
              <option value="pass">pass</option>
              <option value="fail">fail</option>
            </select>
            <textarea name="note" placeholder="Add validation note" required />
            <button type="submit">Add Note</button>
          </form>
          <ul className="list-block">
            {(selectedEvent?.validation_notes || []).map((note) => (
              <li key={note.id}>
                <strong>{note.author}</strong> ({note.outcome}): {note.note}
              </li>
            ))}
          </ul>
        </article>

        <article className="panel">
          <h2>Review Outcomes</h2>
          <form
            className="inline-form"
            onSubmit={(e) => {
              e.preventDefault();
              handleAddReview(new FormData(e.currentTarget));
              e.currentTarget.reset();
            }}
          >
            <input name="reviewer" placeholder="reviewer" />
            <select name="decision">
              <option value="needs_followup">needs followup</option>
              <option value="approved">approved</option>
              <option value="rejected">rejected</option>
            </select>
            <textarea name="comments" placeholder="Review comments" required />
            <button type="submit">Save Review</button>
          </form>
          <ul className="list-block">
            {(selectedEvent?.review_outcomes || []).map((outcome) => (
              <li key={outcome.id}>
                <strong>{outcome.reviewer}</strong> ({outcome.decision}): {outcome.comments}
              </li>
            ))}
          </ul>
        </article>

        <article className="panel">
          <h2>AI Event Assistant</h2>
          <p className="microcopy">
            Summarizes selected event details and suggests likely issue categories for SWQOps routing.
          </p>
          <textarea
            value={aiInput}
            onChange={(e) => setAiInput(e.target.value)}
            placeholder="Optional context: vendor note, field monitor feedback, link to trace diff"
          />
          <button onClick={handleAiAssist}>Generate Insight</button>
          {aiResult ? (
            <div className="ai-result">
              <h3>Summary</h3>
              <p>{aiResult.summary}</p>
              <p>
                <strong>Category:</strong> {aiResult.suggested_category}
              </p>
              <p>
                <strong>Confidence:</strong> {(aiResult.confidence * 100).toFixed(0)}%
              </p>
              <p>
                <strong>Next Action:</strong> {aiResult.recommended_next_action}
              </p>
            </div>
          ) : null}
        </article>
      </section>

      <section className="panel-grid">
        <article className="panel">
          <h2>SOP Library</h2>
          <ul className="list-block">
            {sops.map((sop) => (
              <li key={sop.id}>
                <div className="sop-title-row">
                  <strong>{sop.title}</strong>
                  <button onClick={() => handleToggleSop(sop)}>{sop.active ? "Disable" : "Enable"}</button>
                </div>
                <p>{sop.content}</p>
                <small>
                  {sop.version} | owner: {sop.owner} | tags: {sop.tags.join(", ")}
                </small>
              </li>
            ))}
          </ul>
        </article>

        <article className="panel">
          <h2>Add SOP</h2>
          <form
            className="inline-form"
            onSubmit={(e) => {
              e.preventDefault();
              handleCreateSop(new FormData(e.currentTarget));
              e.currentTarget.reset();
            }}
          >
            <input name="title" placeholder="SOP Title" required />
            <input name="version" placeholder="v1.0" />
            <input name="owner" placeholder="owner" />
            <input name="tags" placeholder="triage, dataset, vendor" />
            <textarea name="content" placeholder="SOP body" required />
            <button type="submit">Create SOP</button>
          </form>
        </article>
      </section>
    </div>
  );
}

function StatCard({ label, value }) {
  return (
    <article className="stat-card">
      <p>{label}</p>
      <h3>{value}</h3>
    </article>
  );
}

export default App;
