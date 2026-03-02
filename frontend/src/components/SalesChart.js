import React from 'react';
import {
    AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip,
    ResponsiveContainer, Legend
} from 'recharts';

/**
 * Daily sales line/area chart with optional forecast overlay.
 */
const SalesChart = ({ data, title = 'Daily Sales Revenue' }) => {
    const CustomTooltip = ({ active, payload, label }) => {
        if (active && payload && payload.length) {
            return (
                <div style={{
                    background: 'rgba(15, 14, 23, 0.95)',
                    border: '1px solid rgba(255,255,255,0.1)',
                    borderRadius: '10px',
                    padding: '12px 16px',
                    backdropFilter: 'blur(10px)',
                }}>
                    <p style={{ color: '#fff', fontWeight: 600, marginBottom: 6 }}>{label}</p>
                    {payload.map((p, idx) => (
                        <p key={idx} style={{ color: p.color, fontSize: '0.85rem' }}>
                            {p.name}: ${Number(p.value).toLocaleString(undefined, { minimumFractionDigits: 2 })}
                        </p>
                    ))}
                </div>
            );
        }
        return null;
    };

    return (
        <div className="glass-card full-width animate-in delay-2">
            <div className="card-title">{title}</div>
            <div className="chart-container">
                <ResponsiveContainer width="100%" height="100%">
                    <AreaChart data={data} margin={{ top: 5, right: 20, left: 0, bottom: 5 }}>
                        <defs>
                            <linearGradient id="gradRevenue" x1="0" y1="0" x2="0" y2="1">
                                <stop offset="5%" stopColor="#6c63ff" stopOpacity={0.3} />
                                <stop offset="95%" stopColor="#6c63ff" stopOpacity={0} />
                            </linearGradient>
                            <linearGradient id="gradForecast" x1="0" y1="0" x2="0" y2="1">
                                <stop offset="5%" stopColor="#00d2ff" stopOpacity={0.3} />
                                <stop offset="95%" stopColor="#00d2ff" stopOpacity={0} />
                            </linearGradient>
                        </defs>
                        <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
                        <XAxis
                            dataKey="date"
                            tick={{ fill: 'rgba(255,255,255,0.5)', fontSize: 12 }}
                            tickLine={false}
                            axisLine={{ stroke: 'rgba(255,255,255,0.08)' }}
                        />
                        <YAxis
                            tick={{ fill: 'rgba(255,255,255,0.5)', fontSize: 12 }}
                            tickLine={false}
                            axisLine={false}
                            tickFormatter={(v) => `$${(v / 1000).toFixed(0)}k`}
                        />
                        <Tooltip content={<CustomTooltip />} />
                        <Legend wrapperStyle={{ color: 'rgba(255,255,255,0.7)', fontSize: '0.85rem' }} />
                        <Area
                            type="monotone"
                            dataKey="revenue"
                            stroke="#6c63ff"
                            strokeWidth={2.5}
                            fill="url(#gradRevenue)"
                            name="Actual Revenue"
                            dot={false}
                            activeDot={{ r: 5, fill: '#6c63ff', stroke: '#fff', strokeWidth: 2 }}
                        />
                        {data[0]?.predicted !== undefined && (
                            <Area
                                type="monotone"
                                dataKey="predicted"
                                stroke="#00d2ff"
                                strokeWidth={2}
                                strokeDasharray="6 4"
                                fill="url(#gradForecast)"
                                name="Forecast"
                                dot={false}
                                activeDot={{ r: 5, fill: '#00d2ff', stroke: '#fff', strokeWidth: 2 }}
                            />
                        )}
                    </AreaChart>
                </ResponsiveContainer>
            </div>
        </div>
    );
};

export default SalesChart;
