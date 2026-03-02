/**
 * API Service - Axios configuration and endpoint wrappers.
 */
import axios from 'axios';

const API_BASE = process.env.REACT_APP_API_URL || 'http://localhost:8000';

const api = axios.create({
    baseURL: `${API_BASE}/api/v1`,
    headers: { 'Content-Type': 'application/json' },
    timeout: 30000,
});

// JWT Token interceptor
api.interceptors.request.use((config) => {
    const token = localStorage.getItem('access_token');
    if (token) {
        config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
});

// Response error handling
api.interceptors.response.use(
    (response) => response,
    (error) => {
        if (error.response?.status === 401) {
            localStorage.removeItem('access_token');
        }
        return Promise.reject(error);
    }
);

// --- Auth ---
export const login = async (username, password) => {
    const formData = new URLSearchParams();
    formData.append('username', username);
    formData.append('password', password);
    const response = await axios.post(`${API_BASE}/api/v1/auth/login`, formData);
    localStorage.setItem('access_token', response.data.access_token);
    return response.data;
};

// --- Sales ---
export const getDailySales = (days = 30) =>
    api.get(`/sales/daily?days=${days}`).then((r) => r.data);

export const getSalesSummary = (startDate, endDate) =>
    api.get('/sales/summary', { params: { start_date: startDate, end_date: endDate } }).then((r) => r.data);

export const getSalesByCategory = (days = 30) =>
    api.get(`/sales/by-category?days=${days}`).then((r) => r.data);

// --- Forecasts ---
export const triggerForecast = (modelName, horizonDays = 30, productId = null) =>
    api.post('/forecasts/trigger', {
        model_name: modelName,
        horizon_days: horizonDays,
        product_id: productId,
    }).then((r) => r.data);

export const getLatestForecasts = (modelName = null) =>
    api.get('/forecasts/latest', { params: { model_name: modelName } }).then((r) => r.data);

export const compareForecastActual = (modelName, days = 30) =>
    api.get(`/forecasts/compare?model_name=${modelName}&days=${days}`).then((r) => r.data);

// --- Reports ---
export const getDailyReport = (date = null) =>
    api.get('/reports/daily', { params: { report_date: date } }).then((r) => r.data);

export const getMonthlyHeatmap = (year, month) =>
    api.get('/reports/monthly-heatmap', { params: { year, month } }).then((r) => r.data);

// --- Models ---
export const getModelPerformances = () =>
    api.get('/models/comparison').then((r) => r.data);

export const getBestModel = (metric = 'mae') =>
    api.get(`/models/best?metric=${metric}`).then((r) => r.data);

// --- Events ---
export const getUpcomingEvents = (days = 30) =>
    api.get(`/events/upcoming?days=${days}`).then((r) => r.data);

export default api;
