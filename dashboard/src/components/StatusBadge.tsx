import { CheckCircle, Clock, AlertTriangle } from 'lucide-react';

interface StatusBadgeProps {
  status: 'processing' | 'completed' | 'requires_attention' | string;
}

export function StatusBadge({ status }: StatusBadgeProps) {
  const config: Record<string, { icon: typeof CheckCircle; label: string; color: string; bg: string; border: string }> = {
    processing: {
      icon: Clock,
      label: 'Processing',
      color: '#60a5fa',
      bg: 'rgba(96,165,250,0.12)',
      border: 'rgba(96,165,250,0.3)',
    },
    completed: {
      icon: CheckCircle,
      label: 'Completed',
      color: '#4ade80',
      bg: 'rgba(74,222,128,0.12)',
      border: 'rgba(74,222,128,0.3)',
    },
    requires_attention: {
      icon: AlertTriangle,
      label: 'Needs Attention',
      color: '#fb923c',
      bg: 'rgba(251,146,60,0.12)',
      border: 'rgba(251,146,60,0.3)',
    },
  };

  const cfg = config[status] || config['processing'];
  const { icon: Icon, label, color, bg, border } = cfg;

  return (
    <div className="flex items-center gap-1.5 px-3 py-1.5 rounded-full text-xs font-semibold"
      style={{ background: bg, border: `1px solid ${border}`, color }}>
      <Icon className="w-3.5 h-3.5" />
      {label}
    </div>
  );
}
