'use client';

import { useEffect, useState } from 'react';
import { api, TimeSeriesData } from '@/lib/api';
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  ReferenceLine
} from 'recharts';

interface SensorChartProps {
  sensorId: string | null;
}

const formatTick = (value: string) => {
  const date = new Date(value);
  return date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
};

const CustomTooltip = ({ active, payload }: any) => {
  if (!active || !payload || !payload.length) return null;

  const data = payload[0].payload;
  return (
    <div className="bg-gray-800 border border-gray-700 rounded-lg p-3 shadow-xl">
      <p className="text-xs text-gray-400">{formatTick(data.timestamp)}</p>
      <p className="text-lg font-semibold text-white mt-1">
        {data.value.toFixed(2)} {data.unit}
      </p>
    </div>
  );
};

export default function SensorChart({ sensorId }: SensorChartProps) {
  const [data, setData] = useState<TimeSeriesData | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!sensorId) return;

    const fetchData = async () => {
      setLoading(true);
      setError(null);
      try {
        const result = await api.getSensorTimeSeries(sensorId, 24);
        setData(result);
      } catch (err) {
        setError('Failed to load sensor data');
        console.error(err);
      } finally {
        setLoading(false);
      }
    };

    fetchData();
  }, [sensorId]);

  if (!sensorId) {
    return (
      <div className="h-[250px] flex items-center justify-center text-gray-400">
        Select a sensor to view data
      </div>
    );
  }

  if (loading) {
    return (
      <div className="h-[250px] flex items-center justify-center">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary-500" />
      </div>
    );
  }

  if (error || !data || data.data.length === 0) {
    return (
      <div className="h-[250px] flex items-center justify-center text-gray-400">
        {error || 'No data available'}
      </div>
    );
  }

  // Determine threshold lines based on sensor type
  const thresholds: Array<{ value: number; label: string; color: string }> = [];
  if (data.sensor_type === 'piezometer' && data.value_field === 'pore_pressure') {
    thresholds.push({ value: 100, label: 'Warning', color: '#f59e0b' });
    thresholds.push({ value: 150, label: 'Critical', color: '#ef4444' });
  } else if (data.sensor_type === 'extensometer' && data.value_field === 'displacement') {
    thresholds.push({ value: 10, label: 'Warning', color: '#f59e0b' });
    thresholds.push({ value: 20, label: 'Critical', color: '#ef4444' });
  } else if (data.sensor_type === 'rain_gauge' && data.value_field === 'rainfall') {
    thresholds.push({ value: 50, label: 'Heavy', color: '#f59e0b' });
    thresholds.push({ value: 100, label: 'Extreme', color: '#ef4444' });
  }

  return (
    <div className="h-[250px]">
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={data.data} margin={{ top: 5, right: 5, bottom: 5, left: 5 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
          <XAxis
            dataKey="timestamp"
            tickFormatter={formatTick}
            stroke="#9CA3AF"
            tick={{ fill: '#9CA3AF', fontSize: 11 }}
          />
          <YAxis
            stroke="#9CA3AF"
            tick={{ fill: '#9CA3AF', fontSize: 11 }}
          />
          <Tooltip content={<CustomTooltip />} />
          <Line
            type="monotone"
            dataKey="value"
            stroke="#14B8A6"
            strokeWidth={2}
            dot={false}
            activeDot={{ r: 4, fill: '#14B8A6' }}
          />
          {thresholds.map(t => (
            <ReferenceLine
              key={t.label}
              y={t.value}
              stroke={t.color}
              strokeDasharray="3 3"
              label={{ value: t.label, fill: t.color, fontSize: 10 }}
            />
          ))}
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
