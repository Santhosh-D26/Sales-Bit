import React from 'react';
import {
    LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip,
    ResponsiveContainer, Legend, ReferenceLine
} from 'recharts';

/**
 * Forecast vs Actual comparison line chart.
 */
const ForecastComparison = ({ data, title = 'Forecast vs Actual' }) => {
    const CustomTooltip = ({ active, payload, label }) => {
        if (active && payload && payload.length) {
            const actual = payload.find((p) => p.dataKey === 'actual');
            const predicted = payload.find((p) => p.dataKey === 'predicted');
            const deviation = actual?.value && predicted?.value
                ? (((actual.value - predicted.value) / predicted.value) * 100).toFixed(1)
                : null;

            return (
                <div style={{
                    background: 'rgba(15, 14, 23, 0.95)',
                    border: '1px solid rgba(255,255,255,0.1)',
                    borderRadius: '10px',
                    padding: '12px 16px',
                    backdropFilter: 'blur(10px)',
                }}>
                    <p style={{ color: '#fff', fontWeight: 600, marginBottom: 6 }}>{label}</p>
                    {actual && (
                        <p style={{ color: '#6c63ff', fontSize: '0.85rem' }}>
                            Actual: ${Number(actual.value).toLocaleString(undefined, { minimumFractionDigits: 2 })}
                        </p>
                    )}
                    {predicted && (
                        <p style={{ color: '#00d2ff', fontSize: '0.85rem' }}>
                            Forecast: ${Number(predicted.value).toLocaleString(undefined, { minimumFractionDigits: 2 })}
                        </p>
                    )}
                    {deviation && (
                        <p style={{
                            color: parseFloat(deviation) >= 0 ? '#00e676' : '#ff5252',
                            fontSize: '0.8rem',
                            marginTop: 4,
                        }}>
                            Deviation: {deviation}%
                        </p>
                    )}
                </div>
            );
        }
        return null;
    };

    return (
        <div className="glass-card full-width animate-in delay-3">
            <div className="card-title">{title}</div>
            <div className="chart-container">
                <ResponsiveContainer width="100%" height="100%">
                    <LineChart data={data} margin={{ top: 5, right: 20, left: 0, bottom: 5 }}>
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
                        <Line
                            type="monotone"
                            dataKey="actual"
                            stroke="#6c63ff"
                            strokeWidth={2.5}
                            name="Actual"
                            dot={false}
                            activeDot={{ r: 5, fill: '#6c63ff', stroke: '#fff', strokeWidth: 2 }}
                        />
                        <Line
                            type="monotone"
                            dataKey="predicted"
                            stroke="#00d2ff"
                            strokeWidth={2}
                            strokeDasharray="6 4"
                            name="Forecast"
                            dot={false}
                            activeDot={{ r: 5, fill: '#00d2ff', stroke: '#fff', strokeWidth: 2 }}
                        />
                    </LineChart>
                </ResponsiveContainer>
            </div>
        </div>
    );
};

export default ForecastComparison;
