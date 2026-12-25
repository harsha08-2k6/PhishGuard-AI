import { forwardRef } from 'react';

export const DataTable = forwardRef(function DataTable(
  { columns = [], rows = [], emptyMessage = 'No data available.', striped = true, hoverable = true, className = '' },
  ref
) {
  if (!rows.length) {
    return (
      <div className="empty-state py-8" ref={ref}>
        <p className="empty-state-title">No matching records</p>
        <p className="empty-state-description">{emptyMessage}</p>
      </div>
    );
  }

  return (
    <div className={`table-container ${className}`} ref={ref}>
      <table className="table" role="grid">
        <thead>
          <tr>
            {columns.map((col) => (
              <th
                key={col.key}
                scope="col"
                className={`px-3.5 py-2.5 text-[11px] font-semibold uppercase tracking-wider text-text-secondary bg-[#F0EAE4] ${
                  col.align === 'right' ? 'text-right' : col.align === 'center' ? 'text-center' : ''
                }`}
                style={{ width: col.width }}
              >
                {col.label}
              </th>
            ))}
          </tr>
        </thead>
        <tbody className="divide-y divide-border-subtle bg-bg-card">
          {rows.map((row, idx) => (
            <tr
              key={row.id ?? row.report_id ?? row.campaign_id ?? row.alert_id ?? row.analysis_id ?? idx}
              className={`transition-colors duration-fast ${hoverable ? 'hover:bg-brand-beige/20' : ''} ${
                striped && idx % 2 === 1 ? 'bg-bg-primary/40' : ''
              }`}
            >
              {columns.map((col) => (
                <td
                  key={col.key}
                  className={`px-3.5 py-2.5 text-[13px] text-text-primary ${
                    col.align === 'right' ? 'text-right' : col.align === 'center' ? 'text-center' : ''
                  }`}
                >
                  {col.render ? col.render(row) : row[col.key]}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
});

DataTable.displayName = 'DataTable';

/* Column helper for common patterns */
export const ColumnHelpers = {
  badge: (value, variant) => {
    const variants = {
      phishing: 'badge-phishing',
      suspicious: 'badge-suspicious',
      legitimate: 'badge-legitimate',
      inconclusive: 'badge-inconclusive',
      low: 'badge-low',
      medium: 'badge-medium',
      high: 'badge-high',
      critical: 'badge-critical',
      active: 'badge-status-active',
      pending: 'badge-status-pending',
      completed: 'badge-status-completed',
      resolved: 'badge-status-resolved',
      new: 'badge-status-new',
      under_investigation: 'badge-status-under_investigation',
      confirmed: 'badge-status-confirmed',
      false_positive: 'badge-status-false_positive',
    };
    return <span className={variants[variant] || 'badge-status'}>{value}</span>;
  },

  riskScore: (score) => {
    let variant = 'low';
    if (score >= 80) variant = 'critical';
    else if (score >= 65) variant = 'high';
    else if (score >= 30) variant = 'medium';
    return <span className={`risk-score risk-score-${variant}`}>{score}/100</span>;
  },

  link: (to, label, className = '') => (
    <a href={to} className={`font-medium text-accent-primary hover:underline ${className}`}>
      {label}
    </a>
  ),

  code: (value) => <code className="code-inline">{value}</code>,

  truncate: (value, length = 40) =>
    value && value.length > length ? `${value.slice(0, length)}...` : value,
};