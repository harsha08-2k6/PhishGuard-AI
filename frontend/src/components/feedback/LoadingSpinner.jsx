export function LoadingSpinner({ label = 'Loading...', size = 'md', className = '', inline = false }) {
  const sizeClasses = {
    sm: 'h-4 w-4 border-1.5',
    md: 'h-6 w-6 border-2',
    lg: 'h-8 w-8 border-2',
    xl: 'h-12 w-12 border-3',
  };

  const labelSizes = {
    sm: 'text-caption',
    md: 'text-body-sm',
    lg: 'text-body-md',
    xl: 'text-body-lg',
  };

  const spinner = (
    <span
      className={`animate-spin rounded-full border-accent-primary/20 border-t-accent-primary ${sizeClasses[size]}`}
      role="status"
      aria-label={label}
    />
  );

  if (inline) {
    return (
      <div className={`inline-flex items-center gap-2 ${labelSizes[size]} text-text-secondary ${className}`} role="status">
        {spinner}
        <span>{label}</span>
      </div>
    );
  }

  return (
    <div className={`flex flex-col items-center justify-center gap-3 ${className}`} role="status">
      {spinner}
      <p className={`${labelSizes[size]} text-text-secondary`}>{label}</p>
    </div>
  );
}

export function LoadingOverlay({ label = 'Loading...', className = '' }) {
  return (
    <div className={`fixed inset-0 z-50 flex items-center justify-center bg-bg-primary/80 backdrop-blur-sm ${className}`} role="status">
      <div className="flex flex-col items-center gap-4 rounded-xl border border-border bg-bg-card p-8 shadow-xl animate-scale-in">
        <LoadingSpinner label={label} size="lg" />
      </div>
    </div>
  );
}

/* Inline loading for buttons and small spaces */
export function InlineLoader({ size = 'sm', className = '' }) {
  return (
    <span
      className={`inline-block animate-spin rounded-full border-accent-primary/20 border-t-accent-primary ${size === 'sm' ? 'h-4 w-4 border-1.5' : 'h-5 w-5 border-2'} ${className}`}
      aria-hidden="true"
    />
  );
}