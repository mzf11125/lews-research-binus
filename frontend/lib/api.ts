/**
 * API Client for LEWS Backend
 */

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

export interface Sensor {
  sensor_id: string;
  name: string;
  latitude: number;
  longitude: number;
  sensor_type: string;
  status: string;
  latest_value?: number;
  risk_level?: string;
}

export interface InSARDataPoint {
  pixel_id: string;
  latitude: number;
  longitude: number;
  velocity: number;
  coherence: number;
  displacement?: number;
}

export interface Alert {
  alert_id: string;
  alert_level: string;
  severity: string;
  latitude: number;
  longitude: number;
  risk_score: number;
  title: string;
  message: string;
  issued_at: string;
  expires_at: string;
  primary_factors?: string[];
}

export interface Measurement {
  id: number;
  sensor_id: string;
  timestamp: string;
  pore_pressure?: number;
  displacement?: number;
  rainfall?: number;
  temperature?: number;
}

export interface DashboardStats {
  total_sensors: number;
  active_sensors: number;
  total_alerts: number;
  active_alerts: number;
  total_measurements_24h: number;
  high_risk_areas: number;
}

export interface DashboardData {
  stats: DashboardStats;
  sensors: Sensor[];
  insar_data: InSARDataPoint[];
  alerts: Alert[];
  recent_measurements: Measurement[];
}

export interface TimeSeriesData {
  sensor_id: string;
  sensor_name: string;
  sensor_type: string;
  value_field: string;
  unit: string;
  data: Array<{
    timestamp: string;
    value: number;
    unit: string;
  }>;
}

class ApiClient {
  private baseUrl: string;

  constructor(baseUrl: string = API_BASE_URL) {
    this.baseUrl = baseUrl;
  }

  private async request<T>(endpoint: string, options?: RequestInit): Promise<T> {
    const url = `${this.baseUrl}${endpoint}`;
    const response = await fetch(url, {
      ...options,
      headers: {
        'Content-Type': 'application/json',
        ...options?.headers,
      },
    });

    if (!response.ok) {
      throw new Error(`API Error: ${response.status} ${response.statusText}`);
    }

    return response.json();
  }

  // Dashboard endpoints
  async getDashboardStats(): Promise<DashboardStats> {
    return this.request<DashboardStats>('/api/v1/dashboard/stats');
  }

  async getCompleteDashboard(): Promise<DashboardData> {
    return this.request<DashboardData>('/api/v1/dashboard/complete');
  }

  async getSensors(sensorType?: string): Promise<Sensor[]> {
    const params = sensorType ? `?sensor_type=${sensorType}` : '';
    return this.request<Sensor[]>(`/api/v1/dashboard/map/sensors${params}`);
  }

  async getInSARData(minCoherence = 0.3): Promise<InSARDataPoint[]> {
    return this.request<InSARDataPoint[]>(`/api/v1/dashboard/map/insar?min_coherence=${minCoherence}`);
  }

  async getAlerts(severity?: string): Promise<Alert[]> {
    const params = severity ? `?severity=${severity}` : '';
    return this.request<Alert[]>(`/api/v1/dashboard/alerts${params}`);
  }

  async getRecentMeasurements(hours = 1): Promise<Measurement[]> {
    return this.request<Measurement[]>(`/api/v1/dashboard/measurements/recent?hours=${hours}`);
  }

  async getSensorTimeSeries(sensorId: string, hours = 24): Promise<TimeSeriesData> {
    return this.request<TimeSeriesData>(`/api/v1/dashboard/measurements/timeseries/${sensorId}?hours=${hours}`);
  }

  async getLandslideEvents(eventType?: string): Promise<any[]> {
    const params = eventType ? `?event_type=${eventType}` : '';
    return this.request<any[]>(`/api/v1/dashboard/events${params}`);
  }

  async predictRisk(latitude: number, longitude: number, radiusM = 500): Promise<any> {
    return this.request<any>(`/api/v1/dashboard/predict-risk?latitude=${latitude}&longitude=${longitude}&radius_m=${radiusM}`);
  }
}

export const api = new ApiClient();
