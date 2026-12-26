import React, { useEffect, useMemo, useState } from "react";
import { Bar, Doughnut, Line } from "react-chartjs-2";
import { motion } from "framer-motion";
import {
  FiActivity,
  FiAlertCircle,
  FiCalendar,
  FiCheckCircle,
  FiDownload,
  FiSearch,
  FiUsers,
  FiX,
} from "react-icons/fi";
import {
  exportAdminUsers,
  getAdminAnalytics,
  getAdminUser,
  getAdminUsers,
  updateAdminUser,
} from "../services/api";

const EMPTY_FILTERS = {
  search: "",
  district: "",
  taluk: "",
  village: "",
  role: "",
  account_status: "",
  from_date: "",
  to_date: "",
};

function formatDate(value) {
  if (!value) return "—";
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? "—" : date.toLocaleString();
}

function StatCard({ icon: Icon, label, value, tone }) {
  return (
    <div className="glass-card p-5 flex items-center gap-4">
      <span className={`p-3 rounded-xl ${tone}`}>
        <Icon size={20} />
      </span>
      <div>
        <p className="text-xs" style={{ color: "var(--c-text-muted)" }}>{label}</p>
        <p className="text-2xl font-black" style={{ color: "var(--c-text)" }}>{value}</p>
      </div>
    </div>
  );
}

function DetailSection({ title, children }) {
  return (
    <section className="glass-card p-5">
      <h3 className="section-heading mb-4">{title}</h3>
      {children}
    </section>
  );
}

export default function AdminPage() {
  const [analytics, setAnalytics] = useState(null);
  const [usersPage, setUsersPage] = useState({
    items: [],
    total: 0,
    page: 1,
    page_size: 25,
    pages: 0,
  });
  const [filters, setFilters] = useState(EMPTY_FILTERS);
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [selectedUser, setSelectedUser] = useState(null);
  const [detailLoading, setDetailLoading] = useState(false);
  const [detailError, setDetailError] = useState("");
  const [updateMessage, setUpdateMessage] = useState("");
  const [editRole, setEditRole] = useState("");
  const [editStatus, setEditStatus] = useState("");
  const [editDeviceId, setEditDeviceId] = useState("");

  async function loadAnalytics() {
    try {
      setAnalytics(await getAdminAnalytics());
    } catch (err) {
      setError(err?.response?.data?.detail || "Unable to load admin analytics.");
    }
  }

  async function loadUsers(nextPage = page, activeFilters = filters) {
    setLoading(true);
    setError("");
    try {
      const params = {
        page: nextPage,
        page_size: 25,
        ...Object.fromEntries(
          Object.entries(activeFilters).filter(([, value]) => value !== "")
        ),
      };
      const data = await getAdminUsers(params);
      setUsersPage(data);
      setPage(nextPage);
    } catch (err) {
      setError(err?.response?.data?.detail || "Unable to load users.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadAnalytics();
  }, []);

  useEffect(() => {
    loadUsers(1);
  }, []);

  function updateFilter(field, value) {
    setFilters((current) => ({ ...current, [field]: value }));
  }

  function applyFilters(event) {
    event.preventDefault();
    loadUsers(1);
  }

  function clearFilters() {
    setFilters(EMPTY_FILTERS);
    setPage(1);
    loadUsers(1, EMPTY_FILTERS);
  }

  async function openUser(userId) {
    setSelectedUser(null);
    setDetailLoading(true);
    setDetailError("");
    setUpdateMessage("");
    try {
      const detail = await getAdminUser(userId);
      setSelectedUser(detail);
      setEditRole(detail.user.role);
      setEditStatus(detail.user.account_status);
      setEditDeviceId(detail.user.device_id || "");
    } catch (err) {
      setDetailError(err?.response?.data?.detail || "Unable to load user details.");
    } finally {
      setDetailLoading(false);
    }
  }

  async function saveUserChanges() {
    if (!selectedUser) return;
    setUpdateMessage("");
    try {
      const updated = await updateAdminUser(selectedUser.user.id, {
        role: editRole,
        account_status: editStatus,
        device_id: editDeviceId || null,
      });
      setSelectedUser((current) => ({ ...current, user: updated }));
      setUpdateMessage("User settings updated successfully.");
      await loadUsers(page);
      await loadAnalytics();
    } catch (err) {
      setUpdateMessage(err?.response?.data?.detail || "Unable to update the user. Please try again.");
    }
  }

  async function downloadCsv() {
    try {
      const blob = await exportAdminUsers(
        Object.fromEntries(
          Object.entries(filters).filter(([, value]) => value !== "")
        )
      );
      const url = URL.createObjectURL(blob);
      const anchor = document.createElement("a");
      anchor.href = url;
      anchor.download = "your-farm-ai-users.csv";
      anchor.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      setError(err?.response?.data?.detail || "Unable to export users. Please try again.");
    }
  }

  const registrationChart = useMemo(() => ({
    labels: analytics?.registration_trends.map((item) => item.month) || [],
    datasets: [{
      label: "Registrations",
      data: analytics?.registration_trends.map((item) => item.count) || [],
      borderColor: "#34d399",
      backgroundColor: "rgba(52,211,153,0.18)",
      fill: true,
      tension: 0.35,
    }],
  }), [analytics]);

  const roleChart = useMemo(() => ({
    labels: Object.keys(analytics?.role_counts || {}),
    datasets: [{
      data: Object.values(analytics?.role_counts || {}),
      backgroundColor: ["#34d399", "#38bdf8", "#a78bfa", "#fbbf24"],
      borderWidth: 0,
    }],
  }), [analytics]);

  const districtChart = useMemo(() => ({
    labels: analytics?.district_counts.map((item) => item.district) || [],
    datasets: [{
      label: "Users",
      data: analytics?.district_counts.map((item) => item.count) || [],
      backgroundColor: "rgba(52,211,153,0.7)",
      borderRadius: 8,
    }],
  }), [analytics]);

  return (
    <div className="page-container">
      <div className="flex items-start justify-between mb-6 gap-4 flex-wrap">
        <div>
          <h1 className="text-2xl font-black" style={{ color: "var(--c-text)" }}>
            Admin Dashboard
          </h1>
          <p className="text-sm mt-1" style={{ color: "var(--c-text-muted)" }}>
            Registered-user and platform analytics
          </p>
        </div>
        <button onClick={downloadCsv} className="btn-glass flex items-center gap-2">
          <FiDownload size={15} /> Export CSV
        </button>
      </div>

      {error && (
        <div className="glass-alert glass-alert-error mb-5">
          <FiAlertCircle size={15} /> {error}
        </div>
      )}

      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4 mb-6">
        <StatCard
          icon={FiUsers}
          label="Registered users"
          value={analytics?.total_users ?? "—"}
          tone="bg-emerald-500/15 text-emerald-400"
        />
        <StatCard
          icon={FiCheckCircle}
          label="Active accounts"
          value={analytics?.active_users ?? "—"}
          tone="bg-sky-500/15 text-sky-400"
        />
        <StatCard
          icon={FiCalendar}
          label="New in the last 30 days"
          value={analytics?.newly_registered_30_days ?? "—"}
          tone="bg-violet-500/15 text-violet-400"
        />
        <StatCard
          icon={FiActivity}
          label="Active in the last 15 minutes"
          value={analytics?.recently_active_15_minutes ?? "—"}
          tone="bg-amber-500/15 text-amber-400"
        />
      </div>

      <div className="grid lg:grid-cols-3 gap-4 mb-6">
        <div className="glass-card p-5 lg:col-span-2">
          <h2 className="section-heading mb-4">Registration trends</h2>
          <div className="h-72">
            <Line
              data={registrationChart}
              options={{ responsive: true, maintainAspectRatio: false }}
            />
          </div>
        </div>
        <div className="glass-card p-5">
          <h2 className="section-heading mb-4">Role distribution</h2>
          <div className="h-72">
            <Doughnut
              data={roleChart}
              options={{ responsive: true, maintainAspectRatio: false }}
            />
          </div>
        </div>
      </div>

      <div className="glass-card p-5 mb-6">
        <h2 className="section-heading mb-4">Users by district</h2>
        <div className="h-72">
          <Bar
            data={districtChart}
            options={{ responsive: true, maintainAspectRatio: false }}
          />
        </div>

        <div className="glass-card p-5 mb-6">
          <h2 className="section-heading mb-4">Top villages by registered users</h2>
          {analytics?.village_counts?.length ? (
            <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-3">
              {analytics.village_counts.map((item) => (
                <div
                  key={`${item.district}-${item.village}`}
                  className="p-3 rounded-xl"
                  style={{ background: "var(--c-surface)" }}
                >
                  <p className="font-semibold" style={{ color: "var(--c-text)" }}>
                    {item.village}
                  </p>
                  <p className="text-xs" style={{ color: "var(--c-text-muted)" }}>
                    {item.district} · {item.count} users
                  </p>
                </div>
              ))}
            </div>
          ) : (
            <p className="text-sm" style={{ color: "var(--c-text-muted)" }}>
              No village statistics are currently available.
            </p>
          )}
        </div>
      </div>

      <form onSubmit={applyFilters} className="glass-card p-5 mb-5">
        <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-3">
          <div className="form-group">
            <label className="form-label">Search</label>
            <div className="relative">
              <FiSearch className="absolute left-3 top-3 text-white/40" size={14} />
              <input
                className="form-field pl-9"
                placeholder="Name, email, or phone"
                value={filters.search}
                onChange={(event) => updateFilter("search", event.target.value)}
              />
            </div>
          </div>
          <div className="form-group">
            <label className="form-label">District</label>
            <input
              className="form-field"
              value={filters.district}
              onChange={(event) => updateFilter("district", event.target.value)}
            />
          </div>
          <div className="form-group">
            <label className="form-label">Taluk</label>
            <input
              className="form-field"
              value={filters.taluk}
              onChange={(event) => updateFilter("taluk", event.target.value)}
            />
          </div>
          <div className="form-group">
            <label className="form-label">Village</label>
            <input
              className="form-field"
              value={filters.village}
              onChange={(event) => updateFilter("village", event.target.value)}
            />
          </div>
          <div className="form-group">
            <label className="form-label">Role</label>
            <select
              className="form-field"
              value={filters.role}
              onChange={(event) => updateFilter("role", event.target.value)}
            >
              <option value="">All roles</option>
              <option value="farmer">Farmer</option>
              <option value="officer">Agriculture Officer</option>
              <option value="researcher">Researcher</option>
              <option value="admin">Administrator</option>
            </select>
          </div>
          <div className="form-group">
            <label className="form-label">Status</label>
            <select
              className="form-field"
              value={filters.account_status}
              onChange={(event) => updateFilter("account_status", event.target.value)}
            >
              <option value="">All statuses</option>
              <option value="active">Active</option>
              <option value="suspended">Suspended</option>
            </select>
          </div>
          <div className="form-group">
            <label className="form-label">Registered From</label>
            <input
              type="date"
              className="form-field"
              value={filters.from_date}
              onChange={(event) => updateFilter("from_date", event.target.value)}
            />
          </div>
          <div className="form-group">
            <label className="form-label">Registered To</label>
            <input
              type="date"
              className="form-field"
              value={filters.to_date}
              onChange={(event) => updateFilter("to_date", event.target.value)}
            />
          </div>
        </div>
        <div className="flex gap-2 mt-4">
          <button type="submit" className="btn-emerald">Apply filters</button>
          <button type="button" onClick={clearFilters} className="btn-glass">
            Clear
          </button>
        </div>
      </form>

      <div className="glass-card overflow-hidden">
        <div className="p-4 border-b" style={{ borderColor: "var(--c-border)" }}>
          <p className="text-sm font-semibold" style={{ color: "var(--c-text)" }}>
            Registered users ({usersPage.total})
          </p>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr style={{ borderBottom: "1px solid var(--c-border)" }}>
                {["Name", "Email", "Role", "Location", "Login", "Status", "Last Activity", "Action"].map((heading) => (
                  <th key={heading} className="px-4 py-3 text-left text-xs" style={{ color: "var(--c-text-faint)" }}>
                    {heading}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {usersPage.items.map((user) => (
                <tr key={user.id} style={{ borderBottom: "1px solid var(--c-border)" }}>
                  <td className="px-4 py-3 font-semibold" style={{ color: "var(--c-text)" }}>{user.name}</td>
                  <td className="px-4 py-3" style={{ color: "var(--c-text-muted)" }}>{user.email}</td>
                  <td className="px-4 py-3 capitalize" style={{ color: "var(--c-text-muted)" }}>{user.role}</td>
                  <td className="px-4 py-3" style={{ color: "var(--c-text-muted)" }}>
                    {[user.district, user.taluk, user.village].filter(Boolean).join(" / ") || "—"}
                  </td>
                  <td className="px-4 py-3 capitalize" style={{ color: "var(--c-text-muted)" }}>{user.login_type}</td>
                  <td className="px-4 py-3">
                    <span className={`pill-badge ${user.account_status === "active" ? "text-emerald-400" : "text-rose-400"}`}>
                      {user.account_status}
                    </span>
                  </td>
                  <td className="px-4 py-3 whitespace-nowrap" style={{ color: "var(--c-text-muted)" }}>
                    {formatDate(user.last_activity_at)}
                  </td>
                  <td className="px-4 py-3">
                    <button onClick={() => openUser(user.id)} className="btn-glass text-xs">
                      View
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          {!loading && usersPage.items.length === 0 && (
            <div className="p-8 text-center text-sm" style={{ color: "var(--c-text-muted)" }}>
              No users match the selected filters.
            </div>
          )}
        </div>
        <div className="p-4 flex items-center justify-between gap-3">
          <p className="text-xs" style={{ color: "var(--c-text-faint)" }}>
            Page {usersPage.page} of {Math.max(usersPage.pages, 1)}
          </p>
          <div className="flex gap-2">
            <button
              disabled={page <= 1}
              onClick={() => loadUsers(page - 1)}
              className="btn-glass disabled:opacity-40"
            >
              Previous
            </button>
            <button
              disabled={page >= usersPage.pages}
              onClick={() => loadUsers(page + 1)}
              className="btn-glass disabled:opacity-40"
            >
              Next
            </button>
          </div>
        </div>
      </div>

      {(detailLoading || selectedUser) && (
        <div className="fixed inset-0 z-[70] bg-black/70 flex items-center justify-center p-4">
          <motion.div
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            className="glass-card w-full max-w-5xl max-h-[92vh] overflow-y-auto p-5"
          >
            <div className="flex items-center justify-between mb-5">
              <h2 className="text-xl font-black" style={{ color: "var(--c-text)" }}>
                User profile
              </h2>
              <button
                onClick={() => setSelectedUser(null)}
                className="p-2 rounded-lg"
                style={{ background: "var(--c-surface)" }}
              >
                <FiX size={18} />
              </button>
            </div>

            {detailLoading && <p className="text-sm">Loading user details…</p>}
            {detailError && (
              <div className="glass-alert glass-alert-error mb-4">
                <FiAlertCircle size={15} /> {detailError}
              </div>
            )}

            {selectedUser && (
              <div className="space-y-4">
                <DetailSection title="Account">
                  {selectedUser.user.profile_picture && (
                    <div className="mb-4">
                      <img
                        src={selectedUser.user.profile_picture}
                        alt={selectedUser.user.name}
                        className="w-20 h-20 rounded-full object-cover"
                        referrerPolicy="no-referrer"
                      />
                    </div>
                  )}
                  <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-4 text-sm">
                    {[
                      ["Name", selectedUser.user.name],
                      ["Email", selectedUser.user.email],
                      ["Phone", selectedUser.user.phone],
                      ["Role", selectedUser.user.role],
                      ["Status", selectedUser.user.account_status],
                      ["Login Type", selectedUser.user.login_type],
                      ["State", selectedUser.user.state],
                      ["District", selectedUser.user.district],
                      ["Taluk", selectedUser.user.taluk],
                      ["Village", selectedUser.user.village],
                      ["Language", selectedUser.user.language],
                      ["Created", formatDate(selectedUser.user.created_at)],
                      ["Last Login", formatDate(selectedUser.user.last_login_at)],
                      ["Last Activity", formatDate(selectedUser.user.last_activity_at)],
                    ].map(([label, value]) => (
                      <div key={label}>
                        <p className="text-xs" style={{ color: "var(--c-text-faint)" }}>{label}</p>
                        <p className="font-semibold break-all" style={{ color: "var(--c-text)" }}>{value || "—"}</p>
                      </div>
                    ))}
                  </div>
                </DetailSection>

                <DetailSection title="Connected Google Accounts">
                  {selectedUser.oauth_accounts.length === 0 ? (
                    <p className="text-sm" style={{ color: "var(--c-text-muted)" }}>
                      This account uses email and password sign-in.
                    </p>
                  ) : (
                    <div className="space-y-2">
                      {selectedUser.oauth_accounts.map((account) => (
                        <div
                          key={`${account.provider}-${account.email}`}
                          className="p-3 rounded-xl"
                          style={{ background: "var(--c-surface)" }}
                        >
                          <p className="font-semibold capitalize" style={{ color: "var(--c-text)" }}>
                            {account.provider}
                          </p>
                          <p className="text-xs" style={{ color: "var(--c-text-muted)" }}>
                            {account.email} · linked {formatDate(account.created_at)}
                          </p>
                        </div>
                      ))}
                    </div>
                  )}
                </DetailSection>

                <DetailSection title="Account management">
                  <div className="grid sm:grid-cols-3 gap-3">
                    <div className="form-group">
                      <label className="form-label">Role</label>
                      <select className="form-field" value={editRole} onChange={(event) => setEditRole(event.target.value)}>
                        <option value="farmer">Farmer</option>
                        <option value="officer">Agriculture Officer</option>
                        <option value="researcher">Researcher</option>
                        <option value="admin">Administrator</option>
                      </select>
                    </div>
                    <div className="form-group">
                      <label className="form-label">Status</label>
                      <select className="form-field" value={editStatus} onChange={(event) => setEditStatus(event.target.value)}>
                        <option value="active">Active</option>
                        <option value="suspended">Suspended</option>
                      </select>
                    </div>
                    <div className="form-group">
                      <label className="form-label">ESP32 device ID</label>
                      <input
                        className="form-field"
                        value={editDeviceId}
                        onChange={(event) => setEditDeviceId(event.target.value)}
                      />
                    </div>
                  </div>
                  <button onClick={saveUserChanges} className="btn-emerald mt-4">
                    Save changes
                  </button>
                  {updateMessage && (
                    <p className="text-sm mt-3" style={{ color: "var(--c-emerald)" }}>{updateMessage}</p>
                  )}
                </DetailSection>

                <DetailSection title="Prediction history">
                  {selectedUser.prediction_history.length === 0 ? (
                    <p className="text-sm" style={{ color: "var(--c-text-muted)" }}>No predictions recorded.</p>
                  ) : (
                    <div className="space-y-2">
                      {selectedUser.prediction_history.map((item) => (
                        <div key={item.id} className="p-3 rounded-xl" style={{ background: "var(--c-surface)" }}>
                          <p className="font-semibold" style={{ color: "var(--c-text)" }}>
                            {item.crop} — {item.prediction} tons/hectare
                          </p>
                          <p className="text-xs" style={{ color: "var(--c-text-muted)" }}>
                            {item.district} / {item.taluk || "—"} / {item.village || "—"} · {formatDate(item.date)}
                          </p>
                        </div>
                      ))}
                    </div>
                  )}
                </DetailSection>

                <DetailSection title="Sensor history">
                  {selectedUser.sensor_history.length === 0 ? (
                    <p className="text-sm" style={{ color: "var(--c-text-muted)" }}>No associated sensor readings.</p>
                  ) : (
                    <div className="overflow-x-auto">
                      <table className="w-full text-sm">
                        <thead>
                          <tr>
                            {["Time", "Temperature", "Humidity", "Soil", "Pump", "Device"].map((heading) => (
                              <th key={heading} className="text-left px-3 py-2 text-xs">{heading}</th>
                            ))}
                          </tr>
                        </thead>
                        <tbody>
                          {selectedUser.sensor_history.map((item) => (
                            <tr key={item.id} style={{ borderTop: "1px solid var(--c-border)" }}>
                              <td className="px-3 py-2">{formatDate(item.timestamp)}</td>
                              <td className="px-3 py-2">{item.temperature}°C</td>
                              <td className="px-3 py-2">{item.humidity}%</td>
                              <td className="px-3 py-2">{item.soil_moisture}%</td>
                              <td className="px-3 py-2">{item.pump_status}</td>
                              <td className="px-3 py-2">{item.device_id || "—"}</td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  )}
                </DetailSection>

                <DetailSection title="Recent activity">
                  {selectedUser.activities.length === 0 ? (
                    <p className="text-sm" style={{ color: "var(--c-text-muted)" }}>No activity records.</p>
                  ) : (
                    <div className="space-y-2">
                      {selectedUser.activities.slice(0, 10).map((item) => (
                        <div key={item.id} className="text-sm flex justify-between gap-3">
                          <span>{item.event_type}{item.details ? ` — ${item.details}` : ""}</span>
                          <span className="text-xs whitespace-nowrap" style={{ color: "var(--c-text-faint)" }}>
                            {formatDate(item.occurred_at)}
                          </span>
                        </div>
                      ))}
                    </div>
                  )}
                </DetailSection>

                <DetailSection title="Audit log">
                  {selectedUser.audit_logs.length === 0 ? (
                    <p className="text-sm" style={{ color: "var(--c-text-muted)" }}>No administrative changes recorded.</p>
                  ) : (
                    <div className="space-y-2">
                      {selectedUser.audit_logs.map((item) => (
                        <div key={item.id} className="text-sm">
                          <p>{item.action}</p>
                          <p className="text-xs" style={{ color: "var(--c-text-faint)" }}>
                            {formatDate(item.created_at)} · {item.details}
                          </p>
                        </div>
                      ))}
                    </div>
                  )}
                </DetailSection>
              </div>
            )}
          </motion.div>
        </div>
      )}
    </div>
  );
}
