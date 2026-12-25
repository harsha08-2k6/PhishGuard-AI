export function Card({
  title,
  subtitle,
  value,
  action,
  footer,
  children,
  className = '',
  variant = 'default',
}) {
  const variants = {
    default: 'card',
    elevated: 'card-elevated',
    outlined: 'card border-border',
    filled: 'card bg-bg-primary',
  };

  const baseClasses = [variants[variant] || variants.default, className]
    .filter(Boolean)
    .join(' ');

  return (
    <div className={baseClasses}>
      {(title || subtitle || action) && (
        <div className="card-header flex items-start justify-between gap-3">
          <div className="min-w-0">
            {title && <h3 className="card-title">{title}</h3>}
            {subtitle && <p className="card-subtitle">{subtitle}</p>}
          </div>
          {action && <div className="shrink-0">{action}</div>}
        </div>
      )}
      {value !== undefined && <p className="card-value">{value}</p>}
      {children}
      {footer && <div className="card-footer">{footer}</div>}
    </div>
  );
}

/* Compact KPI metric block */
export function MetricCard({ title, value, subtitle, accent = 'default', className = '' }) {
  const valueColors = {
    default: 'text-text-primary',
    critical: 'text-critical',
    warning: 'text-warning',
    success: 'text-success',
    info: 'text-info',
  };

  return (
    <div className={`rounded-lg border border-border bg-bg-card px-4 py-3.5 ${className}`}>
      <p className="text-[12px] font-medium text-text-secondary truncate">{title}</p>
      <p className={`mt-1.5 text-[24px] leading-none font-semibold tracking-tight ${valueColors[accent] || valueColors.default}`}>
        {value}
      </p>
      {subtitle && <p className="mt-1.5 text-[11px] text-text-muted truncate">{subtitle}</p>}
    </div>
  );
}
