'use client';

import { useEffect, useState } from 'react';
import { MapContainer, TileLayer, Marker, Popup, CircleMarker, useMap } from 'react-leaflet';
import { Icon, LatLngBounds } from 'leaflet';
import 'leaflet/dist/leaflet.css';
import { Sensor, InSARDataPoint } from '@/lib/api';

// Fix for default marker icons in Next.js
const createIcon = (color: string) => new Icon({
  iconUrl: `data:image/svg+xml,${encodeURIComponent(`
    <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="${color}">
      <path d="M12 2C8.13 2 5 5.13 5 9c0 5.25 7 13 7 13s7-7.75 7-13c0-3.87-3.13-7-7-7zm0 9.5c-1.38 0-2.5-1.12-2.5-2.5s1.12-2.5 2.5-2.5 2.5 1.12 2.5 2.5-1.12 2.5-2.5 2.5z"/>
    </svg>
  `)}`,
  iconSize: [32, 32],
  iconAnchor: [16, 32],
  popupAnchor: [0, -32],
});

const sensorIcons = {
  low: createIcon('#22c55e'),
  medium: createIcon('#f59e0b'),
  high: createIcon('#ef4444'),
  default: createIcon('#14B8A6'),
};

interface MapViewProps {
  sensors: Sensor[];
  insarData: InSARDataPoint[];
  onSensorClick?: (sensorId: string) => void;
}

// Dark mode tile layer
const DARK_TILES = 'https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png';

function MapBounds({ sensors, insarData }: { sensors: Sensor[]; insarData: InSARDataPoint[] }) {
  const map = useMap();

  useEffect(() => {
    if (sensors.length > 0 || insarData.length > 0) {
      const bounds = new LatLngBounds([]);

      sensors.forEach(s => {
        bounds.extend([s.latitude, s.longitude]);
      });

      insarData.forEach(d => {
        bounds.extend([d.latitude, d.longitude]);
      });

      map.fitBounds(bounds, { padding: [50, 50], maxZoom: 14 });
    }
  }, [sensors, insarData, map]);

  return null;
}

export default function MapView({ sensors, insarData, onSensorClick }: MapViewProps) {
  const [isClient, setIsClient] = useState(false);

  useEffect(() => {
    setIsClient(true);
  }, []);

  if (!isClient) {
    return (
      <div className="h-[500px] bg-gray-800 rounded-xl flex items-center justify-center">
        <div className="text-gray-400">Loading map...</div>
      </div>
    );
  }

  // Center point (Bogor area)
  const center: [number, number] = [-6.595, 106.793];

  // Get risk color for sensor
  const getSensorRiskColor = (sensor: Sensor) => {
    if (sensor.risk_level === 'high') return 'high';
    if (sensor.risk_level === 'medium') return 'medium';
    if (sensor.risk_level === 'low') return 'low';
    return 'default';
  };

  // Get velocity color for InSAR
  const getVelocityColor = (velocity: number) => {
    if (velocity < -50) return '#ef4444'; // High subsidence
    if (velocity < -30) return '#f59e0b'; // Medium subsidence
    if (velocity < -15) return '#3b82f6'; // Low subsidence
    return '#22c55e'; // Stable
  };

  return (
    <MapContainer
      center={center}
      zoom={13}
      className="h-[500px] rounded-lg z-0"
      style={{ background: '#1a1a2e' }}
    >
      <TileLayer
        url={DARK_TILES}
        attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors &copy; <a href="https://carto.com/attributions">CARTO</a>'
        subdomains="abcd"
        maxZoom={20}
      />

      <MapBounds sensors={sensors} insarData={insarData} />

      {/* Sensor markers */}
      {sensors.map(sensor => (
        <Marker
          key={sensor.sensor_id}
          position={[sensor.latitude, sensor.longitude]}
          icon={sensorIcons[getSensorRiskColor(sensor)]}
          eventHandlers={{
            click: () => onSensorClick?.(sensor.sensor_id),
          }}
        >
          <Popup className="dark-popup">
            <div className="text-gray-900">
              <h3 className="font-semibold">{sensor.name}</h3>
              <p className="text-sm text-gray-600">{sensor.sensor_type}</p>
              <p className="text-sm text-gray-600">Status: {sensor.status}</p>
              {sensor.latest_value !== undefined && (
                <p className="text-sm font-medium mt-2">
                  Latest: {sensor.latest_value.toFixed(1)}
                </p>
              )}
              {sensor.risk_level && (
                <span className={`inline-block px-2 py-1 rounded text-xs mt-2 ${
                  sensor.risk_level === 'high' ? 'bg-red-100 text-red-700' :
                  sensor.risk_level === 'medium' ? 'bg-yellow-100 text-yellow-700' :
                  'bg-green-100 text-green-700'
                }`}>
                  {sensor.risk_level} risk
                </span>
              )}
            </div>
          </Popup>
        </Marker>
      ))}

      {/* InSAR data points */}
      {insarData.map(pixel => (
        <CircleMarker
          key={pixel.pixel_id}
          center={[pixel.latitude, pixel.longitude]}
          radius={4}
          fillColor={getVelocityColor(pixel.velocity)}
          color={getVelocityColor(pixel.velocity)}
          weight={1}
          opacity={0.7}
          fillOpacity={0.5}
        >
          <Popup>
            <div className="text-gray-900">
              <h3 className="font-semibold">InSAR Pixel {pixel.pixel_id}</h3>
              <p className="text-sm text-gray-600">
                Velocity: <span className="font-medium">{pixel.velocity} mm/yr</span>
              </p>
              <p className="text-sm text-gray-600">
                Coherence: {(pixel.coherence * 100).toFixed(0)}%
              </p>
              {pixel.displacement !== undefined && (
                <p className="text-sm text-gray-600">
                  Displacement: {pixel.displacement} mm
                </p>
              )}
            </div>
          </Popup>
        </CircleMarker>
      ))}
    </MapContainer>
  );
}
