import apiClient from './apiClient';

export const phishingService = {
  checkHealth: () => apiClient.get('/v1/health'),
  getUsers: () => apiClient.get('/v1/users'),

  // Employee & Admin Reports
  submitReport: (payload) => apiClient.post('/v1/reports', payload),
  submitEmlReport: (file, reportedByUserId = '', useLlm = true) => {
    const formData = new FormData();
    formData.append('file', file);
    if (reportedByUserId) formData.append('reported_by_user_id', reportedByUserId);
    formData.append('use_llm', String(useLlm));
    return apiClient.post('/v1/reports/upload', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
      timeout: 30000,
    });
  },
  getReports: (params = {}) => apiClient.get('/v1/reports', { params }),
  getReportDetail: (reportId) => apiClient.get(`/v1/reports/${reportId}`),
  reanalyzeReport: (reportId, useLlm = true) =>
    apiClient.post(`/v1/reports/${reportId}/reanalyze?use_llm=${useLlm}`),

  // Campaigns
  getCampaigns: () => apiClient.get('/v1/campaigns'),
  getCampaignDetail: (campaignId) => apiClient.get(`/v1/campaigns/${campaignId}`),
  updateCampaignStatus: (campaignId, status) =>
    apiClient.patch(`/v1/campaigns/${campaignId}/status`, { status }),

  // Dashboard
  getDashboardSummary: () => apiClient.get('/v1/dashboard/summary'),
  getDashboardTrends: () => apiClient.get('/v1/dashboard/trends'),
  getTopIndicators: (limit = 10) => apiClient.get('/v1/dashboard/top-indicators', { params: { limit } }),

  // Threat Intelligence Sources
  getIntelSources: () => apiClient.get('/v1/intelligence/sources'),
  refreshIntelSource: (source) => apiClient.post(`/v1/intelligence/sources/${source}/refresh`),

  // Extension Analysis & Promotion
  getExtensionAnalysis: (analysisId) => apiClient.get(`/extension/analysis/${analysisId}`),
  reportExtensionWebsite: (payload) => apiClient.post('/extension/report/website', payload),
  reportExtensionEmail: (payload) => apiClient.post('/extension/report/email', payload),

  // BrandShield Intelligence
  getBrandShield: (params = {}) => apiClient.get('/v1/brandshield', { params }),

  // Active Shield Telemetry
  getActiveShield: () => apiClient.get('/v1/active-shield'),

  // Security Alerts
  getAlerts: () => apiClient.get('/v1/alerts'),
  createAlert: (payload) => apiClient.post('/v1/alerts', payload),
  updateAlertStatus: (alertId, status) =>
    apiClient.patch(`/v1/alerts/${alertId}/status`, { status }),
};
