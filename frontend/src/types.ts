export type AuthUser = {
  id: string;
  username: string;
  role: "admin" | "viewer";
};

export type LoginCredentials = {
  username: string;
  password: string;
};

export type TokenResponse = {
  access_token: string;
  token_type: "bearer";
  expires_in: number;
};

export type Device = {
  device_id: string;
  name?: string;
  device_type: string;
  ipv4_address: string;
  status: string;
};

export type DeviceRegistration = {
  device_id: string;
  name?: string;
  device_type: "router" | "switch" | "server";
  ipv4_address: string;
};

export type DeviceFilters = {
  search: string;
  status: string;
  device_type: string;
};

export type DeviceAnalytics = {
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
