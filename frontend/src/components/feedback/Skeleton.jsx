export { LoadingSpinner, InlineLoader } from './LoadingSpinner';

export function Skeleton({ className = '', style }) {
  return (
    <div
      className={`skeleton ${className}`}
      style={style}
      aria-hidden="true"
    />
  );
}

export function SkeletonCard({ className = '' }) {
  return (
    <div className={`skeleton-card ${className}`} />
  );
}

export function SkeletonTable({ rows = 5, columns = 4, className = '' }) {
  return (
    <div className={`table-container ${className}`}>
      <table className="table">
        <thead>
          <tr>
            {Array.from({ length: columns }).map((_, i) => (
              <th key={i} className="px-4 py-3">
                <Skeleton className="skeleton-text" />
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {Array.from({ length: rows }).map((_, rowIdx) => (
            <tr key={rowIdx}>
              {Array.from({ length: columns }).map((_, colIdx) => (
                <td key={colIdx} className="px-4 py-3">
                  <Skeleton className="skeleton-text" style={{ width: '80%' }} />
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export function SkeletonText({ lines = 3, className = '' }) {
  return (
    <div className={`space-y-2 ${className}`}>
      {Array.from({ length: lines }).map((_, i) => (
        <Skeleton
          key={i}
          className="skeleton-text"
          style={{ width: i === lines - 1 ? '60%' : '100%' }}
        />
      ))}
    </div>
  );
}

export function SkeletonMetricCard({ className = '' }) {
  return (
    <div className={`card ${className}`}>
      <Skeleton className="skeleton-title w-1/3 mb-2" />
      <Skeleton className="skeleton-text w-1/4 mb-4" />
      <Skeleton className="h-10 w-1/2" />
    </div>
  );
}

export function SkeletonChart({ className = '', height = 'h-64' }) {
  return (
    <div className={`card ${className}`}>
      <Skeleton className="skeleton-title w-1/4 mb-2" />
      <Skeleton className="skeleton-text w-1/3 mb-4" />
      <Skeleton className={`${height} w-full`} />
    </div>
  );
}