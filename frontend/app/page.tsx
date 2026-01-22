'use client';

import { useEffect, useState } from 'react';
import dynamic from 'next/dynamic';
import { api, DashboardStats, Alert, Sensor, InSARDataPoint } from '@/lib/api';

// Dynamically import map component to avoid SSR issues with Leaflet
const MapView = dynamic(() => import('@/components/MapView'), {
  ssr: false,
  loading: () => (
    <div className="h-[500px] bg-gray-800 rounded-xl flex items-center justify-center">
      <div className="text-gray-400">Loading map...</div>
    </div>
  ),
});

import StatCard from '@/components/StatCard';
import AlertPanel from '@/components/AlertPanel';
import SensorChart from '@/components/SensorChart';

export default function DashboardPage() {
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [alerts, setAlerts] = useState<Alert[]>([]);
  const [sensors, setSensors] = useState<Sensor[]>([]);
  const [insarData, setInsarData] = useState<InSARDataPoint[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [selectedSensor, setSelectedSensor] = useState<string | null>(null);
  const [lastUpdate, setLastUpdate] = useState<Date>(new Date());

  useEffect(() => {
    fetchData();
    // Refresh data every 30 seconds
    const interval = setInterval(fetchData, 30000);
    return () => clearInterval(interval);
  }, []);

  const fetchData = async () => {
    try {
      setLoading(true);
      const [statsData, alertsData, sensorsData, insarDataData] = await Promise.all([
        api.getDashboardStats(),
        api.getAlerts(),
        api.getSensors(),
        api.getInSARData(0.4),
      ]);
      setStats(statsData);
      setAlerts(alertsData);
      setSensors(sensorsData);
      setInsarData(insarDataData);
      setLastUpdate(new Date());
      setError(null);
    } catch (err) {
      setError('Failed to fetch dashboard data');
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const getSeverityColor = (severity: string) => {
    switch (severity) {
      case 'critical': return 'text-danger-500 bg-danger-500/10 border-danger-500/20';
      case 'high': return 'text-danger-400 bg-danger-400/10 border-danger-400/20';
      case 'medium': return 'text-warning-500 bg-warning-500/10 border-warning-500/20';
      default: return 'text-success-500 bg-success-500/10 border-success-500/20';
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-gray-900 via-gray-800 to-gray-900">
      {/* Header */}
      <header className="border-b border-gray-700 bg-gray-900/80 backdrop-blur-sm sticky top-0 z-40">
        <div className="max-w-[1800px] mx-auto px-4 py-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-4">
              <div className="flex items-center gap-2">
                <svg className="w-8 h-8 text-primary-500" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z" />
                </svg>
                <div>
                  <h1 className="text-xl font-bold text-white">LEWS</h1>
                  <p className="text-xs text-gray-400">Landslide Early Warning System</p>
                </div>
              </div>
              <div className="h-8 w-px bg-gray-700" />
              <div className="flex items-center gap-2 text-sm text-gray-400">
                <span className={`w-2 h-2 rounded-full ${stats?.active_alerts ? 'bg-danger-500 animate-pulse' : 'bg-success-500'}`} />
                <span>System {stats?.active_alerts ? 'Alert' : 'Normal'}</span>
              </div>
            </div>

            <div className="flex items-center gap-4">
              <div className="text-right text-sm text-gray-400">
                <div>Last updated</div>
                <div className="font-mono text-gray-300">{lastUpdate.toLocaleTimeString()}</div>
              </div>
              <button
                onClick={fetchData}
                disabled={loading}
                className="btn btn-secondary flex items-center gap-2"
              >
                <svg className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
                </svg>
                Refresh
              </button>
            </div>
          </div>
        </div>
      </header>

      <main className="max-w-[1800px] mx-auto px-4 py-6">
        {error && (
          <div className="mb-6 p-4 bg-danger-500/10 border border-danger-500/20 rounded-lg text-danger-400 flex items-center gap-3">
            <svg className="w-5 h-5 flex-shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
            {error}
          </div>
        )}

        {/* Stats Grid */}
        <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-4 mb-6">
          <StatCard
            title="Total Sensors"
            value={stats?.total_sensors ?? 0}
            icon="sensor"
            color="primary"
          />
          <StatCard
            title="Active"
            value={stats?.active_sensors ?? 0}
            icon="check"
            color="success"
          />
          <StatCard
            title="Alerts"
            value={stats?.active_alerts ?? 0}
            icon="alert"
            color={stats?.active_alerts ? 'danger' : 'success'}
          />
          <StatCard
            title="24h Measurements"
            value={stats?.total_measurements_24h ?? 0}
            icon="chart"
            color="secondary"
          />
          <StatCard
            title="High Risk Areas"
            value={stats?.high_risk_areas ?? 0}
            icon="warning"
            color="warning"
          />
          <StatCard
            title="InSAR Pixels"
            value={insarData.length}
            icon="satellite"
            color="primary"
          />
        </div>

        {/* Main Content Grid */}
        <div className="grid lg:grid-cols-3 gap-6">
          {/* Map Section */}
          <div className="lg:col-span-2">
            <div className="card p-4">
              <div className="flex items-center justify-between mb-4">
                <h2 className="text-lg font-semibold text-white">Geospatial Monitoring</h2>
                <div className="flex items-center gap-4 text-xs text-gray-400">
                  <span className="flex items-center gap-1">
                    <span className="w-3 h-3 rounded-full bg-primary-500" /> Sensors
                  </span>
                  <span className="flex items-center gap-1">
                    <span className="w-3 h-3 rounded-full bg-secondary-500" /> InSAR
                  </span>
                </div>
              </div>
              <MapView sensors={sensors} insarData={insarData} onSensorClick={setSelectedSensor} />
            </div>

            {/* Time Series Chart */}
            <div className="card p-4 mt-6">
              <div className="flex items-center justify-between mb-4">
                <h2 className="text-lg font-semibold text-white">
                  Sensor Data Trend
                  {selectedSensor && <span className="text-primary-400 ml-2">({selectedSensor})</span>}
                </h2>
                <div className="flex gap-2">
                  {sensors.slice(0, 5).map(sensor => (
                    <button
                      key={sensor.sensor_id}
                      onClick={() => setSelectedSensor(sensor.sensor_id)}
                      className={`px-3 py-1 text-xs rounded-lg transition-all cursor-pointer ${
                        selectedSensor === sensor.sensor_id
                          ? 'bg-primary-500 text-white'
                          : 'bg-gray-700 text-gray-300 hover:bg-gray-600'
                      }`}
                    >
                      {sensor.sensor_id.split('-').pop()}
                    </button>
                  ))}
                </div>
              </div>
              <SensorChart sensorId={selectedSensor || sensors[0]?.sensor_id} />
            </div>
          </div>

          {/* Sidebar */}
          <div className="space-y-6">
            {/* Alerts Panel */}
            <AlertPanel alerts={alerts} />

            {/* Sensor List */}
            <div className="card p-4">
              <h3 className="text-lg font-semibold text-white mb-4">Active Sensors</h3>
              <div className="space-y-2 max-h-[300px] overflow-y-auto">
                {sensors.map(sensor => (
                  <button
                    key={sensor.sensor_id}
                    onClick={() => setSelectedSensor(sensor.sensor_id)}
                    className={`w-full flex items-center justify-between p-3 rounded-lg transition-all cursor-pointer ${
                      selectedSensor === sensor.sensor_id
                        ? 'bg-primary-500/20 border border-primary-500/30'
                        : 'bg-gray-800/50 hover:bg-gray-700/50 border border-transparent'
                    }`}
                  >
                    <div className="text-left">
                      <div className="text-sm font-medium text-white">{sensor.name}</div>
                      <div className="text-xs text-gray-400">{sensor.sensor_type}</div>
                    </div>
                    <div className="flex items-center gap-2">
                      {sensor.latest_value !== undefined && (
                        <span className="text-sm font-mono text-gray-300">
                          {sensor.latest_value.toFixed(1)}
                        </span>
                      )}
                      <span className={`w-2 h-2 rounded-full ${
                        sensor.risk_level === 'high' ? 'bg-danger-500' :
                        sensor.risk_level === 'medium' ? 'bg-warning-500' :
                        'bg-success-500'
                      }`} />
                    </div>
                  </button>
                ))}
              </div>
            </div>

            {/* Legend */}
            <div className="card p-4">
              <h3 className="text-sm font-semibold text-gray-400 mb-3">Risk Levels</h3>
              <div className="space-y-2">
                <div className="flex items-center gap-2">
                  <span className="w-3 h-3 rounded-full bg-success-500" />
                  <span className="text-sm text-gray-300">Low Risk</span>
                </div>
                <div className="flex items-center gap-2">
                  <span className="w-3 h-3 rounded-full bg-warning-500" />
                  <span className="text-sm text-gray-300">Medium Risk</span>
                </div>
                <div className="flex items-center gap-2">
                  <span className="w-3 h-3 rounded-full bg-danger-500" />
                  <span className="text-sm text-gray-300">High Risk</span>
                </div>
              </div>
            </div>
          </div>
        </div>
      </main>

      {/* Footer */}
      <footer className="border-t border-gray-800 mt-8 py-4">
        <div className="max-w-[1800px] mx-auto px-4 text-center text-sm text-gray-500">
          LEWS - Landslide Early Warning System | Integrated InSAR-IoT-ML Monitoring
        </div>
      </footer>
    </div>
  );
}
