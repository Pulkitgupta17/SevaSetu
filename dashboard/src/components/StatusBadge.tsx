import { CheckCircle, Clock, AlertTriangle } from 'lucide-react';

interface StatusBadgeProps {
  status: 'processing' | 'completed' | 'requires_attention';
}

export function StatusBadge({ status }: StatusBadgeProps) {
  const config = {
    processing: {
      icon: Clock,
      label: 'Processing',
      className: 'bg-blue-100 text-blue-700 border-blue-200'
    },
    completed: {
      icon: CheckCircle,
      label: 'Completed',
      className: 'bg-green-100 text-green-700 border-green-200'
    },
    requires_attention: {
      icon: AlertTriangle,
      label: 'Needs Attention',
      className: 'bg-orange-100 text-orange-700 border-orange-200'
    }
  };

  const { icon: Icon, label, className } = config[status];

  return (
    <div className={`flex items-center gap-2 px-3 py-1 rounded-full border ${className}`}>
      <Icon className="w-4 h-4" />
      <span className="text-sm font-medium">{label}</span>
    </div>
  );
}
