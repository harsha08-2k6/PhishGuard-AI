export function ErrorMessage({ message, className = '', dismissible = false, onDismiss }) {
  if (!message) return null;

  return (
    <div
      role="alert"
      className={`alert alert-error animate-fade-in ${className}`}
    >
      <div className="flex items-start gap-3">
        <svg className="flex-shrink-0 mt-0.5 h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
        </svg>
        <div className="flex-1">
          <p className="text-body-sm font-medium">Error</p>
          <p className="mt-1 text-body-sm">{message}</p>
        </div>
        {dismissible && (
          <button
            type="button"
            onClick={onDismiss}
            className="flex-shrink-0 p-1 text-text-muted hover:text-text-primary transition-colors"
            aria-label="Dismiss error"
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