export function SuccessMessage({ message, className = '', dismissible = false, onDismiss }) {
  if (!message) return null;

  return (
    <div
      role="status"
      className={`alert alert-success animate-fade-in ${className}`}
    >
      <div className="flex items-start gap-3">
        <svg className="flex-shrink-0 mt-0.5 h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
        </svg>
        <div className="flex-1">
          <p className="text-body-sm font-medium">Success</p>
          <p className="mt-1 text-body-sm">{message}</p>
        </div>
        {dismissible && (
          <button
            type="button"
            onClick={onDismiss}
            className="flex-shrink-0 p-1 text-text-muted hover:text-text-primary transition-colors"
            aria-label="Dismiss success message"
          >
            <svg className="h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        )}
      </div>
    </div>
  );
}