/**
 * OPTIONAL TEMPLATE: Multipart File Upload with Progress Callback
 *
 * NOTE: The main app includes a UI file picker at:
 *   frontend/src/components/forms/FileUpload.jsx
 * Use this helper when your backend adds a multipart upload endpoint
 * (e.g. FastAPI UploadFile at POST /api/v1/upload).
 */

import { optionalApiClient } from './axios_client';

/**
 * Upload a File object with optional extra form fields and progress tracking.
 * @param {string} endpoint - Relative API path, e.g. '/v1/documents/upload'
 * @param {File} file - Browser File instance from <input type="file" />
 * @param {Record<string, string>} extraFields - Optional metadata key/value pairs
 * @param {(percent: number) => void} onProgress - Optional upload percentage callback
 */
export async function uploadFileToApi(
  endpoint,
  file,
  extraFields = {},
  onProgress = null
) {
  if (!file) {
    throw new Error('No file provided for upload.');
  }

  const formData = new FormData();
  formData.append('file', file);

  Object.entries(extraFields).forEach(([key, value]) => {
    formData.append(key, value);
  });

  return optionalApiClient.post(endpoint, formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
    timeout: 60000, // Longer timeout for file uploads
    onUploadProgress: (progressEvent) => {
      if (onProgress && progressEvent.total) {
        const percent = Math.round(
          (progressEvent.loaded * 100) / progressEvent.total
        );
        onProgress(percent);
      }
    },
  });
}

/*
 * Example React usage:
 *
 * const [progress, setProgress] = useState(0);
 * const res = await uploadFileToApi('/v1/documents/upload', file, { category: 'pdf' }, setProgress);
 */
