import React, { useState, useEffect, useCallback } from 'react';
import MetricCard from './components/MetricCard';
import SalesChart from './components/SalesChart';
import CategoryPieChart from './components/CategoryPieChart';
import Heatmap from './components/Heatmap';
import ForecastAccuracy from './components/ForecastAccuracy';
import ForecastComparison from './components/ForecastComparison';
import {
    getDailySales,
    getSalesSummary,
    getSalesByCategory,
    getMonthlyHeatmap,
    getModelPerformances,
    compareForecastActual,
    triggerForecast,
    login,
} from './services/api';

/**
 * Main Dashboard Application.
 */
function App() {
    // Auth state
    const [isLoggedIn, setIsLoggedIn] = useState(!!localStorage.getItem('access_token'));
    const [loginForm, setLoginForm] = useState({ username: '', password: '' });
    const [loginError, setLoginError] = useState('');

    // Dashboard data
    const [dailySales, setDailySales] = useState([]);
    const [summary, setSummary] = useState(null);
    const [categories, setCategories] = useState([]);
    const [heatmapData, setHeatmapData] = useState([]);
    const [modelPerfs, setModelPerfs] = useState([]);
    const [comparison, setComparison] = useState([]);
    const [loading, setLoading] = useState(true);
    const [forecastLoading, setForecastLoading] = useState(false);
    const [selectedModel, setSelectedModel] = useState('arima');

    // Demo data fallback
    const generateDemoData = useCallback(() => {
        const today = new Date();
        const sales = [];
        const compData = [];
        for (let i = 29; i >= 0; i--) {
            const d = new Date(today);
            d.setDate(d.getDate() - i);
            const dateStr = d.toISOString().split('T')[0];
            const base = 1200 + Math.sin(i * 0.5) * 400 + Math.random() * 300;
            const forecast = 1200 + Math.sin(i * 0.5) * 380 + 50;
            sales.push({ date: dateStr, revenue: Math.round(base * 100) / 100, units: Math.floor(base / 30), transactions: Math.floor(base / 80) });
            compData.push({ date: dateStr, actual: Math.round(base * 100) / 100, predicted: Math.round(forecast * 100) / 100 });
        }
        return { sales, compData };
    }, []);

    const generateDemoCategories = () => [
        { category: 'Tops', revenue: 12450.0, units: 415 },
        { category: 'Bottoms', revenue: 9820.0, units: 164 },
        { category: 'Outerwear', revenue: 7500.0, units: 50 },
        { category: 'Dresses', revenue: 5400.0, units: 120 },
        { category: 'Footwear', revenue: 4500.0, units: 50 },
        { category: 'Accessories', revenue: 2500.0, units: 100 },
    ];

    const generateDemoHeatmap = () => {
        const data = [];
        for (let day = 1; day <= 28; day++) {
            const d = new Date(2025, 1, day);
            data.push({
                date: d.toISOString().split('T')[0],
                day: day,
                weekday: d.getDay() === 0 ? 6 : d.getDay() - 1,
                revenue: Math.round(800 + Math.random() * 1500),
                units: Math.floor(20 + Math.random() * 60),
            });
        }
        return data;
    };

    const generateDemoModels = () => [
        { model_name: 'ARIMA', version: '20250301', mae: 45.23, rmse: 62.18, mape: 8.5, r_squared: 0.87 },
        { model_name: 'Prophet', version: '20250301', mae: 38.91, rmse: 55.44, mape: 6.2, r_squared: 0.91 },
        { model_name: 'LSTM', version: '20250301', mae: 32.15, rmse: 48.72, mape: 5.1, r_squared: 0.94 },
    ];

    // Fetch dashboard data
    const fetchData = useCallback(async () => {
        setLoading(true);
        try {
            const [salesData, summaryData, catData, heatData, modelData, compData] = await Promise.allSettled([
                getDailySales(30),
                getSalesSummary(),
                getSalesByCategory(30),
                getMonthlyHeatmap(2025, new Date().getMonth() + 1),
                getModelPerformances(),
                compareForecastActual(selectedModel, 30),
            ]);

            if (salesData.status === 'fulfilled') setDailySales(salesData.value);
            if (summaryData.status === 'fulfilled') setSummary(summaryData.value);
            if (catData.status === 'fulfilled') setCategories(catData.value);
            if (heatData.status === 'fulfilled') setHeatmapData(heatData.value);
            if (modelData.status === 'fulfilled') setModelPerfs(modelData.value);
            if (compData.status === 'fulfilled') setComparison(compData.value);
        } catch (err) {
            console.log('Using demo data (API unavailable)');
            const demo = generateDemoData();
            setDailySales(demo.sales);
            setComparison(demo.compData);
            setSummary({ total_sales: 42580.50, total_quantity: 1248, avg_order_value: 34.12, total_transactions: 1248 });
            setCategories(generateDemoCategories());
            setHeatmapData(generateDemoHeatmap());
            setModelPerfs(generateDemoModels());
        }
        setLoading(false);
    }, [selectedModel, generateDemoData]);

    useEffect(() => {
        if (isLoggedIn) {
            fetchData();
        } else {
            // Load demo data immediately for non-logged-in view
            const demo = generateDemoData();
            setDailySales(demo.sales);
            setComparison(demo.compData);
            setSummary({ total_sales: 42580.50, total_quantity: 1248, avg_order_value: 34.12, total_transactions: 1248 });
            setCategories(generateDemoCategories());
            setHeatmapData(generateDemoHeatmap());
            setModelPerfs(generateDemoModels());
            setLoading(false);
        }
    }, [isLoggedIn, fetchData, generateDemoData]);

    // Login handler
    const handleLogin = async (e) => {
        e.preventDefault();
        try {
            await login(loginForm.username, loginForm.password);
            setIsLoggedIn(true);
            setLoginError('');
        } catch {
            setLoginError('Invalid credentials. Try admin / admin123');
        }
    };

    // Trigger forecast
    const handleForecast = async () => {
        setForecastLoading(true);
        try {
            await triggerForecast(selectedModel, 30);
            await fetchData();
        } catch (err) {
            console.error('Forecast trigger failed:', err);
        }
        setForecastLoading(false);
    };

    if (loading) {
        return (
            <div className="app-container">
                <div className="loading-spinner">
                    <div className="spinner" />
                </div>
            </div>
        );
    }

    return (
        <div className="app-container">
            {/* Header */}
            <header className="dashboard-header">
                <div style={{ display: 'flex', alignItems: 'center', gap: '20px' }}>
                    <img src="/logo.png" alt="MA'AT Metrics Logo" style={{ height: '60px', objectFit: 'contain' }} />
                    <div>
                        <h1>MA'AT Metrics</h1>
                        <p className="subtitle">Balancing Data. Predicting Growth.</p>
                    </div>
                </div>
                <div className="header-actions">
                    <div className="select-wrapper">
                        <select value={selectedModel} onChange={(e) => setSelectedModel(e.target.value)}>
                            <option value="arima">ARIMA</option>
                            <option value="prophet">Prophet</option>
                            <option value="lstm">LSTM</option>
                        </select>
                    </div>
                    <button className="btn btn-primary" onClick={handleForecast} disabled={forecastLoading}>
                        {forecastLoading ? '⏳ Generating...' : '🔮 Run Forecast'}
                    </button>
                    {!isLoggedIn && (
                        <button className="btn btn-secondary" onClick={() => setIsLoggedIn(true)}>
                            🔐 Login
                        </button>
                    )}
                </div>
            </header>

            {/* KPI Metrics */}
            <div className="dashboard-grid">
                <MetricCard
                    icon="💰"
                    label="Total Revenue"
                    value={`$${(summary?.total_sales || 0).toLocaleString(undefined, { minimumFractionDigits: 2 })}`}
                    change={12.5}
                    changeType="positive"
                    color="blue"
                    delay={1}
                />
                <MetricCard
                    icon="📦"
                    label="Units Sold"
                    value={(summary?.total_quantity || 0).toLocaleString()}
                    change={8.3}
                    changeType="positive"
                    color="cyan"
                    delay={2}
                />
                <MetricCard
                    icon="🧾"
                    label="Avg. Order Value"
                    value={`$${(summary?.avg_order_value || 0).toFixed(2)}`}
                    change={3.2}
                    changeType="positive"
                    color="green"
                    delay={3}
                />
                <MetricCard
                    icon="📈"
                    label="Transactions"
                    value={(summary?.total_transactions || 0).toLocaleString()}
                    change={5.1}
                    changeType="positive"
                    color="orange"
                    delay={4}
                />

                {/* Sales Chart */}
                <SalesChart data={dailySales} title="Daily Sales Revenue (Last 30 Days)" />

                {/* Forecast vs Actual */}
                <ForecastComparison data={comparison} title={`${selectedModel.toUpperCase()} Forecast vs Actual`} />

                {/* Category Pie + Heatmap */}
                <CategoryPieChart data={categories} />
                <Heatmap data={heatmapData} title="Monthly Revenue Heatmap" />

                {/* Forecast Accuracy */}
                <ForecastAccuracy models={modelPerfs} />
            </div>
        </div>
    );
}

export default App;
