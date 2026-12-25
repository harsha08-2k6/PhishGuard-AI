export function ResultsDisplay({ title = 'Output', result, className = '', copyable = true }) {
  if (!result) return null;

  const formatted = typeof result === 'string' ? result : JSON.stringify(result, null, 2);

  return (
    <div className={`code-block ${className}`}>
      <div className="mb-3 flex items-center justify-between">
        <span className="text-caption font-semibold uppercase tracking-wider text-text-muted">
          {title}
        </span>
        {copyable && (
          <button
            type="button"
            onClick={() => navigator.clipboard.writeText(formatted)}
            className="btn-ghost btn-icon btn-sm text-text-muted hover:text-text-primary"
            aria-label="Copy to clipboard"
          >
            <svg className="h-4 w-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8 5H6a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2v-1M8 5a2 2 0 002 2h2a2 2 0 002-2M8 5a2 2 0 012-2h2a2 2 0 012 2m0 0h2a2 2 0 012 2v3m2 4H10m0 0l3-3m-3 3l3 3" />
            </svg>
          </button>
        )}
      </div>
      <pre className="overflow-x-auto whitespace-pre-wrap text-body-sm leading-relaxed text-text-primary font-mono">
        {formatted}
      </pre>
    </div>
  );
}