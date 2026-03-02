import React from 'react';
import { PieChart, Pie, Cell, Tooltip, ResponsiveContainer, Legend } from 'recharts';

const COLORS = ['#6c63ff', '#00d2ff', '#00e676', '#ff9100', '#e040fb', '#ff4081', '#ffd740', '#69f0ae'];

/**
 * Category sales pie/donut chart.
 */
const CategoryPieChart = ({ data, title = 'Sales by Category' }) => {
    const CustomTooltip = ({ active, payload }) => {
        if (active && payload && payload.length) {
            return (
                <div style={{
                    background: 'rgba(15, 14, 23, 0.95)',
                    border: '1px solid rgba(255,255,255,0.1)',
                    borderRadius: '10px',
                    padding: '10px 14px',
                    backdropFilter: 'blur(10px)',
                }}>
                    <p style={{ color: '#fff', fontWeight: 600 }}>{payload[0].name}</p>
                    <p style={{ color: payload[0].payload.fill, fontSize: '0.85rem' }}>
                        Revenue: ${Number(payload[0].value).toLocaleString(undefined, { minimumFractionDigits: 2 })}
                    </p>
                </div>
            );
        }
        return null;
    };

    const renderLabel = ({ name, percent }) =>
        percent > 0.05 ? `${(percent * 100).toFixed(0)}%` : '';

    return (
        <div className="glass-card half-width animate-in delay-3">
            <div className="card-title">{title}</div>
            <div className="chart-container">
                <ResponsiveContainer width="100%" height="100%">
                    <PieChart>
                        <Pie
                            data={data}
                            cx="50%"
                            cy="50%"
                            innerRadius={60}
                            outerRadius={100}
                            paddingAngle={3}
                            dataKey="revenue"
                            nameKey="category"
                            label={renderLabel}
                            labelLine={false}
                            animationBegin={200}
                            animationDuration={1000}
                        >
                            {data.map((_, index) => (
                                <Cell
                                    key={`cell-${index}`}
                                    fill={COLORS[index % COLORS.length]}
                                    stroke="transparent"
                                />
                            ))}
                        </Pie>
                        <Tooltip content={<CustomTooltip />} />
                        <Legend
                            wrapperStyle={{ color: 'rgba(255,255,255,0.7)', fontSize: '0.8rem' }}
                            iconType="circle"
                        />
                    </PieChart>
                </ResponsiveContainer>
            </div>
        </div>
    );
};

export default CategoryPieChart;
