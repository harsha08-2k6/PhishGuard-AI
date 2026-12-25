import { useState } from 'react';

export function FileUpload({
  label = 'Upload File',
  accept = '.txt,.md,.pdf,.json,.csv,.eml',
  onFileSelect,
  error,
  disabled = false,
  className = '',
  helperText,
  multiple = false,
}) {
  const [fileName, setFileName] = useState('');
  const [dragging, setDragging] = useState(false);

  const handleChange = (event) => {
    const file = event.target.files?.[0];
    if (file) {
      setFileName(file.name);
      if (onFileSelect) onFileSelect(file);
    }
  };

  const handleDragOver = (e) => {
    e.preventDefault();
    if (!disabled) setDragging(true);
  };

  const handleDragLeave = (e) => {
    e.preventDefault();
    setDragging(false);
  };

  const handleDrop = (e) => {
    e.preventDefault();
    setDragging(false);
    if (disabled) return;
    const file = e.dataTransfer.files?.[0];
    if (file) {
      setFileName(file.name);
      if (onFileSelect) onFileSelect(file);
    }
  };

  const dropZoneClass = [
    'flex cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed p-6 text-center transition-all duration-fast',
    disabled ? 'opacity-50 cursor-not-allowed' : '',
    dragging ? 'border-accent-primary bg-accent-primary/5' : 'border-border bg-bg-secondary hover:border-accent-primary/50 hover:bg-bg-card',
    error && 'border-danger bg-danger/5',
    className,
  ]
    .filter(Boolean)
    .join(' ');

  return (
    <div className="space-y-1.5">
      {label && <span className="label">{label}</span>}
      <div className={dropZoneClass} onDragOver={handleDragOver} onDragLeave={handleDragLeave} onDrop={handleDrop}>
        <input
          type="file"
          accept={accept}
          multiple={multiple}
          onChange={handleChange}
          disabled={disabled}
          className="hidden"
          aria-describedby={error ? 'file-error' : helperText ? 'file-helper' : undefined}
        />
        <svg className="h-10 w-10 text-text-muted mb-3" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12" />
        </svg>
        <p className="text-body-sm font-medium text-text-primary">
          {fileName ? `Selected: {fileName}` : 'Drag & drop or click to select'}
        </p>
        <p className="mt-1 text-caption text-text-muted">Supported: {accept}</p>
      </div>
      {error && (
        <p id="file-error" className="text-caption text-danger" role="alert">
          {error}
        </p>
      )}
      {helperText && !error && (
        <p id="file-helper" className="text-caption text-text-muted">
          {helperText}
        </p>
      )}
    </div>
  );
}