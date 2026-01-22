interface StatCardProps {
  title: string;
  value: number;
  icon: 'sensor' | 'check' | 'alert' | 'chart' | 'warning' | 'satellite';
  color: 'primary' | 'secondary' | 'success' | 'danger' | 'warning';
}

const iconMap = {
  sensor: (
    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 3v2m6-2v2M9 19v2m6-2v2M5 9H3m2 6H3m18-6h-2m2 6h-2M7 19h10a2 2 0 002-2V7a2 2 0 00-2-2H7a2 2 0 00-2 2v10a2 2 0 002 2zM9 9h6v6H9V9z" />
  ),
  check: (
    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
  ),
  alert: (
    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
  ),
  chart: (
    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M7 12l3-3 3 3 4-4M8 21l4-4 4 4M3 4h18M4 4h16v12a1 1 0 01-1 1H5a1 1 0 01-1-1V4z" />
  ),
  warning: (
    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
  ),
  satellite: (
    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M3.055 11H5a2 2 0 012 2v1a2 2 0 002 2 2 2 0 012 2v2.945M8 3.935V5.5A2.5 2.5 0 0010.5 8h.5a2 2 0 012 2 2 2 0 104 0 2 2 0 012-2h1.064M15 20.488V18a2 2 0 012-2h3.064M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
  ),
};

const colorMap = {
  primary: 'bg-primary-500/10 text-primary-400 border-primary-500/20',
  secondary: 'bg-secondary-500/10 text-secondary-400 border-secondary-500/20',
  success: 'bg-success-500/10 text-success-400 border-success-500/20',
  danger: 'bg-danger-500/10 text-danger-400 border-danger-500/20',
  warning: 'bg-warning-500/10 text-warning-400 border-warning-500/20',
};

const glowMap = {
  primary: 'hover:shadow-glow',
  secondary: 'hover:shadow-glow',
  success: '',
  danger: 'hover:shadow-glow-danger',
  warning: '',
};

export default function StatCard({ title, value, icon, color }: StatCardProps) {
  return (
    <div className={`card p-4 transition-all duration-300 ${glowMap[color]}`}>
      <div className="flex items-start justify-between">
        <div>
          <p className="text-sm text-gray-400 mb-1">{title}</p>
          <p className="text-2xl font-bold text-white">{value.toLocaleString()}</p>
        </div>
        <div className={`p-2 rounded-lg border ${colorMap[color]}`}>
          <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            {iconMap[icon]}
          </svg>
        </div>
      </div>
    </div>
  );
}
