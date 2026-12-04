import { FormEvent, useEffect, useState } from "react";

type Device = {
  device_id: string;
  name?: string;
  device_type: string;
  ipv4_address: string;
  status: string;
};

type DeviceRegistration = {
  device_id: string;
  name?: string;
  device_type: "router" | "switch" | "server";
  ipv4_address: string;
};

type DeviceFilters = {
  search: string;
  status: string;
  device_type: string;
};

type DeviceAnalytics = {
  summary: {
    total_devices: number;
    online_devices: number;
    offline_devices: number;
    total_alerts: number;
    repeated_alert_device_count: number;
  };
  devices_by_type: {
    device_type: string;
    total_devices: number;
    online_count: number;
    offline_count: number;
  }[];
  alert_counts_by_device: {
    device_id: string;
    device_name: string;
    alert_count: number;
    latest_alert_at: string | null;
  }[];
  repeated_alert_devices: {
    device_id: string;
    device_name: string;
    alert_count: number;
    latest_alert_at: string | null;
  }[];
  latest_alerts: {
    id: string;
    device_id: string;
    device_name: string;
    alert_type: string;
    message: string;
    timestamp: string;
  }[];
};

function isDevice(value: unknown): value is Device {
  if (typeof value !== "object" || value === null) return false;
  const device = value as Record<string, unknown>;
  return (
    typeof device.device_id === "string" &&
    (device.name === undefined || typeof device.name === "string") &&
    typeof device.device_type === "string" &&
    typeof device.ipv4_address === "string" &&
    typeof device.status === "string"
  );
}

function isValidIPv4Address(value: string): boolean {
  const octets = value.split(".");
  return (
    octets.length === 4 &&
    octets.every((octet) => /^\d{1,3}$/.test(octet) && Number(octet) <= 255)
  );
}

async function getErrorMessage(response: Response): Promise<string> {
  try {
    const body: unknown = await response.json();
    if (typeof body === "object" && body !== null && "detail" in body) {
      const detail = body.detail;
      if (typeof detail === "string") return detail;
      if (Array.isArray(detail)) {
        return detail
          .map((issue: unknown) => {
            if (typeof issue === "object" && issue !== null && "msg" in issue) {
              return String(issue.msg);
            }
            return "";
          })
          .filter(Boolean)
          .join("; ");
      }
    }
  } catch {
    // Keep an HTTP-specific message when the response body isn't JSON.
  }
  return `Request failed (HTTP ${response.status}).`;
}

async function fetchDevices(
  filters: DeviceFilters | null,
  signal: AbortSignal,
): Promise<Device[]> {
  const params = new URLSearchParams();
  if (filters?.search) params.set("search", filters.search);
  if (filters?.status) params.set("status", filters.status);
  if (filters?.device_type) params.set("device_type", filters.device_type);
  const query = params.size > 0 ? `?${params.toString()}` : "";
  const response = await fetch(`/devices${query}`, { signal });
  if (!response.ok) throw new Error(await getErrorMessage(response));

  const payload: unknown = await response.json();
  if (!Array.isArray(payload) || !payload.every(isDevice)) {
    throw new Error("The device API returned an invalid response.");
  }
  return payload;
}

function isDeviceAnalytics(value: unknown): value is DeviceAnalytics {
  if (typeof value !== "object" || value === null) return false;
  const analytics = value as Record<string, unknown>;
  if (typeof analytics.summary !== "object" || analytics.summary === null) return false;
  const summary = analytics.summary as Record<string, unknown>;
  const isNumber = (field: unknown) => typeof field === "number" && Number.isFinite(field);
  const isDeviceTypeGroup = (item: unknown) => {
    if (typeof item !== "object" || item === null) return false;
    const row = item as Record<string, unknown>;
    return (
      typeof row.device_type === "string" &&
      isNumber(row.total_devices) &&
      isNumber(row.online_count) &&
      isNumber(row.offline_count)
    );
  };
  const isDeviceAlertRow = (item: unknown) => {
    if (typeof item !== "object" || item === null) return false;
    const row = item as Record<string, unknown>;
    return (
      typeof row.device_id === "string" &&
      typeof row.device_name === "string" &&
      isNumber(row.alert_count) &&
      (row.latest_alert_at === null || typeof row.latest_alert_at === "string")
    );
  };
  const isLatestAlert = (item: unknown) => {
    if (typeof item !== "object" || item === null) return false;
    const row = item as Record<string, unknown>;
    return (
      typeof row.id === "string" &&
      typeof row.device_id === "string" &&
      typeof row.device_name === "string" &&
      typeof row.alert_type === "string" &&
      typeof row.message === "string" &&
      typeof row.timestamp === "string"
    );
  };
  return (
    ["total_devices", "online_devices", "offline_devices", "total_alerts",
      "repeated_alert_device_count"].every((key) => isNumber(summary[key])) &&
    Array.isArray(analytics.devices_by_type) &&
    analytics.devices_by_type.every(isDeviceTypeGroup) &&
    Array.isArray(analytics.alert_counts_by_device) &&
    analytics.alert_counts_by_device.every(isDeviceAlertRow) &&
    Array.isArray(analytics.repeated_alert_devices) &&
    analytics.repeated_alert_devices.every(isDeviceAlertRow) &&
    Array.isArray(analytics.latest_alerts) &&
    analytics.latest_alerts.every(isLatestAlert)
  );
}

async function fetchDeviceAnalytics(signal: AbortSignal): Promise<DeviceAnalytics> {
  const response = await fetch("/analytics/devices", { signal });
  if (!response.ok) throw new Error(await getErrorMessage(response));
  const payload: unknown = await response.json();
  if (!isDeviceAnalytics(payload)) {
    throw new Error("The device analytics API returned an invalid response.");
  }
  return payload;
}

function App() {
  const [inventory, setInventory] = useState<Device[]>([]);
  const [devices, setDevices] = useState<Device[]>([]);
  const [analytics, setAnalytics] = useState<DeviceAnalytics | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [search, setSearch] = useState("");
  const [debouncedSearch, setDebouncedSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [deviceTypeFilter, setDeviceTypeFilter] = useState("");
  const [refreshKey, setRefreshKey] = useState(0);
  const [isFormOpen, setIsFormOpen] = useState(false);
  const [successMessage, setSuccessMessage] = useState("");

  useEffect(() => {
    const timeout = window.setTimeout(() => setDebouncedSearch(search.trim()), 250);
    return () => window.clearTimeout(timeout);
  }, [search]);

  useEffect(() => {
    const controller = new AbortController();
    const filters = {
      search: debouncedSearch,
      status: statusFilter,
      device_type: deviceTypeFilter,
    };

    async function loadDevices() {
      setLoading(true);
      setError(null);
      try {
        const [allDevices, filteredDevices, deviceAnalytics] = await Promise.all([
          fetchDevices(null, controller.signal),
          fetchDevices(filters, controller.signal),
          fetchDeviceAnalytics(controller.signal),
        ]);
        setInventory(allDevices);
        setDevices(filteredDevices);
        setAnalytics(deviceAnalytics);
      } catch (loadError) {
        if (loadError instanceof Error && loadError.name === "AbortError") return;
        setError(
          loadError instanceof Error
            ? loadError.message
            : "Unable to load devices. Please try again.",
        );
      } finally {
        if (!controller.signal.aborted) setLoading(false);
      }
    }

    void loadDevices();
    return () => controller.abort();
  }, [debouncedSearch, statusFilter, deviceTypeFilter, refreshKey]);

  const onlineCount = inventory.filter((device) => device.status === "online").length;
  const offlineCount = inventory.filter((device) => device.status === "offline").length;
  const hasFilters = Boolean(search.trim() || statusFilter || deviceTypeFilter);

  function clearFilters() {
    setSearch("");
    setStatusFilter("");
    setDeviceTypeFilter("");
  }

  function handleRegistrationSuccess(device: Device) {
    setIsFormOpen(false);
    setSuccessMessage(`${device.name || device.device_id} was added successfully.`);
    setRefreshKey((key) => key + 1);
    window.setTimeout(() => setSuccessMessage(""), 5000);
  }

  return (
    <main className="dashboard">
      <header className="page-header">
        <div className="brand-lockup">
          <div className="brand-mark" aria-hidden="true">N</div>
          <div>
            <p className="eyebrow">NETWORK OPERATIONS</p>
            <h1>NetPulse</h1>
            <p className="subtitle">Live overview of your network devices</p>
          </div>
        </div>
        <button className="primary-button add-device-button" onClick={() => setIsFormOpen(true)}>
          <span aria-hidden="true">＋</span> Add Device
        </button>
      </header>

      {successMessage && (
        <p className="success-message" role="status">{successMessage}</p>
      )}
      {loading && <p className="state-message" role="status">Loading devices…</p>}
      {error && <p className="state-message error-message" role="alert">{error}</p>}

      {!loading && !error && (
        <>
          <section className="summary-grid" aria-label="Device summary">
            <SummaryCard label="Total Devices" count={inventory.length} tone="total" />
            <SummaryCard label="Online Devices" count={onlineCount} tone="online" />
            <SummaryCard label="Offline Devices" count={offlineCount} tone="offline" />
          </section>

          {analytics && <AnalyticsPanel analytics={analytics} />}

          <section className="inventory-panel" aria-labelledby="inventory-title">
            <div className="panel-heading">
              <div>
                <p className="eyebrow">FLEET</p>
                <h2 id="inventory-title">Device inventory</h2>
              </div>
              <span className="device-count">
                {devices.length} {devices.length === 1 ? "device" : "devices"}
              </span>
            </div>

            <div className="filter-toolbar">
              <div className="search-field">
                <label htmlFor="device-search">Search devices</label>
                <input
                  id="device-search"
                  type="search"
                  placeholder="Search by name, ID, or IP"
                  value={search}
                  onChange={(event) => setSearch(event.target.value)}
                />
              </div>
              <div className="select-field">
                <label htmlFor="status-filter">Status</label>
                <select
                  id="status-filter"
                  value={statusFilter}
                  onChange={(event) => setStatusFilter(event.target.value)}
                >
                  <option value="">All statuses</option>
                  <option value="online">Online</option>
                  <option value="offline">Offline</option>
                </select>
              </div>
              <div className="select-field">
                <label htmlFor="type-filter">Device type</label>
                <select
                  id="type-filter"
                  value={deviceTypeFilter}
                  onChange={(event) => setDeviceTypeFilter(event.target.value)}
                >
                  <option value="">All types</option>
                  <option value="router">Router</option>
                  <option value="switch">Switch</option>
                  <option value="server">Server</option>
                </select>
              </div>
              <button
                className="clear-filters-button"
                onClick={clearFilters}
                disabled={!hasFilters}
              >
                Clear Filters
              </button>
            </div>

            {devices.length === 0 ? (
              <p className="empty-message">
                {hasFilters
                  ? "No devices match your search and filters."
                  : "No devices are registered yet."}
              </p>
            ) : (
              <div className="table-scroll">
                <table>
                  <caption className="visually-hidden">Registered network devices</caption>
                  <thead>
                    <tr>
                      <th scope="col">ID</th>
                      <th scope="col">Name</th>
                      <th scope="col">Type</th>
                      <th scope="col">IP address</th>
                      <th scope="col">Status</th>
                    </tr>
                  </thead>
                  <tbody>
                    {devices.map((device) => (
                      <tr key={device.device_id}>
                        <td className="device-id">{device.device_id}</td>
                        <td>{device.name || device.device_id}</td>
                        <td className="device-type">{device.device_type}</td>
                        <td className="device-ip">{device.ipv4_address}</td>
                        <td>
                          <span className={`status-badge ${device.status}`}>
                            <span className="status-dot" aria-hidden="true" />
                            {device.status}
                          </span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </section>
        </>
      )}

      {isFormOpen && (
        <DeviceRegistrationForm
          onClose={() => setIsFormOpen(false)}
          onSuccess={handleRegistrationSuccess}
        />
      )}
    </main>
  );
}

function DeviceRegistrationForm({
  onClose,
  onSuccess,
}: {
  onClose: () => void;
  onSuccess: (device: Device) => void;
}) {
  const [deviceId, setDeviceId] = useState("");
  const [name, setName] = useState("");
  const [deviceType, setDeviceType] = useState<DeviceRegistration["device_type"]>("router");
  const [ipAddress, setIpAddress] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");

  async function submitRegistration(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");

    if (!deviceId.trim()) {
      setError("Device ID is required.");
      return;
    }
    if (!isValidIPv4Address(ipAddress.trim())) {
      setError("Enter a valid IPv4 address with four octets between 0 and 255.");
      return;
    }

    const registration: DeviceRegistration = {
      device_id: deviceId.trim(),
      name: name.trim() || undefined,
      device_type: deviceType,
      ipv4_address: ipAddress.trim(),
    };

    setSubmitting(true);
    try {
      const response = await fetch("/devices", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(registration),
      });
      if (!response.ok) throw new Error(await getErrorMessage(response));

      const payload: unknown = await response.json();
      if (!isDevice(payload)) {
        throw new Error("The registration response was invalid.");
      }
      onSuccess(payload);
    } catch (registrationError) {
      setError(
        registrationError instanceof Error
          ? registrationError.message
          : "Unable to register device. Please try again.",
      );
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <dialog
      className="registration-dialog"
      open
      aria-labelledby="registration-title"
      onCancel={(event) => {
        event.preventDefault();
        if (!submitting) onClose();
      }}
      onClick={(event) => {
        if (event.target === event.currentTarget && !submitting) onClose();
      }}
    >
      <section className="registration-card">
        <div className="registration-heading">
          <div>
            <p className="eyebrow">DEVICE MANAGEMENT</p>
            <h2 id="registration-title">Add a device</h2>
            <p className="form-description">Register a device in your network inventory.</p>
          </div>
          <button
            className="icon-button"
            type="button"
            aria-label="Close form"
            onClick={onClose}
            disabled={submitting}
          >
            ×
          </button>
        </div>

        <form className="registration-form" onSubmit={submitRegistration}>
          <label>
            Device ID
            <input
              autoFocus
              required
              maxLength={50}
              value={deviceId}
              onChange={(event) => setDeviceId(event.target.value)}
              placeholder="e.g. RTR-106"
            />
          </label>
          <label>
            Device name <span className="optional-label">(optional)</span>
            <input
              maxLength={100}
              value={name}
              onChange={(event) => setName(event.target.value)}
              placeholder="e.g. Chennai-Edge-Router"
            />
          </label>
          <label>
            Device type
            <select
              required
              value={deviceType}
              onChange={(event) =>
                setDeviceType(event.target.value as DeviceRegistration["device_type"])
              }
            >
              <option value="router">Router</option>
              <option value="switch">Switch</option>
              <option value="server">Server</option>
            </select>
          </label>
          <label>
            IP address
            <input
              required
              type="text"
              inputMode="decimal"
              maxLength={15}
              pattern="(?:[0-9]{1,3}\.){3}[0-9]{1,3}"
              value={ipAddress}
              onChange={(event) => setIpAddress(event.target.value)}
              placeholder="e.g. 192.168.80.10"
            />
          </label>

          {error && <p className="form-error" role="alert">{error}</p>}

          <div className="form-actions">
            <button
              className="secondary-button"
              type="button"
              onClick={onClose}
              disabled={submitting}
            >
              Cancel
            </button>
            <button className="primary-button" type="submit" disabled={submitting}>
              {submitting ? "Adding device…" : "Add Device"}
            </button>
          </div>
        </form>
      </section>
    </dialog>
  );
}

function SummaryCard({
  label,
  count,
  tone,
}: {
  label: string;
  count: number;
  tone: "total" | "online" | "offline";
}) {
  return (
    <article className={`summary-card ${tone}`}>
      <p>{label}</p>
      <strong>{count}</strong>
      <span className="card-accent" aria-hidden="true" />
    </article>
  );
}

function AnalyticsPanel({ analytics }: { analytics: DeviceAnalytics }) {
  return (
    <section className="analytics-section" aria-label="Device and alert analytics">
      <section className="analytics-panel" aria-labelledby="device-analytics-title">
        <div className="panel-heading">
          <div>
            <p className="eyebrow">DISTRIBUTION</p>
            <h2 id="device-analytics-title">Device analytics</h2>
          </div>
        </div>
        <div className="type-chart">
          {analytics.devices_by_type.map((group) => {
            const total = group.online_count + group.offline_count;
            const onlineWidth = total ? (group.online_count / total) * 100 : 0;
            const offlineWidth = total ? (group.offline_count / total) * 100 : 0;
            return (
              <div className="type-chart-row" key={group.device_type}>
                <div className="type-chart-heading">
                  <span>{group.device_type}</span>
                  <span>{group.total_devices} devices</span>
                </div>
                <div
                  className="stacked-bar"
                  role="img"
                  aria-label={`${group.device_type}: ${group.online_count} online, ${group.offline_count} offline`}
                >
                  {group.online_count > 0 && (
                    <span
                      className="bar-online"
                      style={{ width: `${onlineWidth}%` }}
                    >
                      {group.online_count} online
                    </span>
                  )}
                  {group.offline_count > 0 && (
                    <span
                      className="bar-offline"
                      style={{ width: `${offlineWidth}%` }}
                    >
                      {group.offline_count} offline
                    </span>
                  )}
                  {total === 0 && <span className="bar-empty">No devices</span>}
                </div>
              </div>
            );
          })}
        </div>
      </section>

      <section className="analytics-panel" aria-labelledby="alert-analytics-title">
        <div className="panel-heading">
          <div>
            <p className="eyebrow">RECENT ACTIVITY</p>
            <h2 id="alert-analytics-title">Alert analytics</h2>
          </div>
        </div>
        <div className="alert-totals" aria-label="Alert totals">
          <div>
            <span>Total alerts</span>
            <strong>{analytics.summary.total_alerts}</strong>
          </div>
          <div>
            <span>Repeated-alert devices</span>
            <strong>{analytics.summary.repeated_alert_device_count}</strong>
          </div>
        </div>

        <div className="analytics-subsection">
          <h3>Repeated-alert devices</h3>
          {analytics.repeated_alert_devices.length === 0 ? (
            <p className="analytics-empty">No devices have repeated alerts.</p>
          ) : (
            <div className="table-scroll">
              <table>
                <caption className="visually-hidden">Devices with multiple alerts</caption>
                <thead>
                  <tr>
                    <th scope="col">Device</th>
                    <th scope="col">Alert count</th>
                    <th scope="col">Latest alert</th>
                  </tr>
                </thead>
                <tbody>
                  {analytics.repeated_alert_devices.map((device) => (
                    <tr key={device.device_id}>
                      <td>
                        <span className="alert-device-name">{device.device_name}</span>
                        <span className="alert-device-id">{device.device_id}</span>
                      </td>
                      <td>{device.alert_count}</td>
                      <td>{formatTimestamp(device.latest_alert_at)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>

        <div className="analytics-subsection latest-alerts">
          <h3>Latest alerts</h3>
          {analytics.latest_alerts.length === 0 ? (
            <p className="analytics-empty">No alerts have been recorded.</p>
          ) : (
            <ul className="latest-alert-list">
              {analytics.latest_alerts.map((alert) => (
                <li key={alert.id} className="latest-alert-card">
                  <div className="latest-alert-topline">
                    <span className="alert-device-name">{alert.device_name}</span>
                    <time dateTime={alert.timestamp}>{formatTimestamp(alert.timestamp)}</time>
                  </div>
                  <p>{alert.message}</p>
                  <span className="alert-device-id">
                    {alert.device_id} · {alert.alert_type}
                  </span>
                </li>
              ))}
            </ul>
          )}
        </div>
      </section>
    </section>
  );
}

function formatTimestamp(timestamp: string | null): string {
  if (!timestamp) return "—";
  const date = new Date(timestamp);
  return Number.isNaN(date.getTime()) ? timestamp : date.toLocaleString();
}

export default App;
