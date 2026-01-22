'use client';

import { Alert } from '@/lib/api';

interface AlertPanelProps {
  alerts: Alert[];
}

const alertLevelColors = {
  advisory: 'bg-warning-500/10 text-warning-400 border-warning-500/20',
  watch: 'bg-danger-500/10 text-danger-400 border-danger-500/20',
  warning: 'bg-danger-500/20 text-danger-300 border-danger-500/40 animate-pulse-slow',
};

const alertLevelIcons = {
  advisory: (
    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
  ),
  watch: (
    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
  ),
  warning: (
    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M20.618 5.984A11.955 11.955 0 0112 2.944a11.955 11.955 0 01-8.618 3.04A12.02 12.02 0 003 9c0 5.591 3.824 10.29 9 11.622 5.176-1.332 9-6.03 9-11.622 0-1.042-.133-2.052-.382-3.016zM12 9v2m0 4h.01" />
  ),
};

export default function AlertPanel({ alerts }: AlertPanelProps) {
  const activeAlerts = alerts.filter(a => a.status === 'active');

  return (
    <div className="card p-4">
      <div className="flex items-center justify-between mb-4">
        <h3 className="text-lg font-semibold text-white">Active Alerts</h3>
        <span className={`px-2 py-1 rounded-lg text-xs font-medium ${
          activeAlerts.length > 0 ? 'bg-danger-500/20 text-danger-400' : 'bg-success-500/20 text-success-400'
        }`}>
          {activeAlerts.length} Active
        </span>
      </div>

      {activeAlerts.length === 0 ? (
        <div className="py-8 text-center text-gray-400">
          <svg className="w-12 h-12 mx-auto mb-3 text-success-500" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
          </svg>
          <p>No active alerts</p>
          <p className="text-xs mt-1">All systems operating normally</p>
        </div>
      ) : (
        <div className="space-y-3 max-h-[400px] overflow-y-auto">
          {activeAlerts.map(alert => (
            <div
              key={alert.alert_id}
              className={`p-3 rounded-lg border ${alertLevelColors[alert.alert_level as keyof typeof alertLevelColors]}`}
            >
              <div className="flex items-start gap-3">
                <svg className="w-5 h-5 flex-shrink-0 mt-0.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  {alertLevelIcons[alert.alert_level as keyof typeof alertLevelIcons]}
                </svg>
                <div className="flex-1 min-w-0">
                  <h4 className="font-medium text-sm text-white">{alert.title}</h4>
                  <p className="text-xs text-gray-300 mt-1">{alert.message}</p>
                  <div className="flex items-center gap-3 mt-2 text-xs text-gray-400">
                    <span>Risk: {(alert.risk_score * 100).toFixed(0)}%</span>
                    <span>•</span>
                    <span>{new Date(alert.issued_at).toLocaleTimeString()}</span>
                  </div>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
