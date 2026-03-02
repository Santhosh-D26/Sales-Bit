import React from 'react';

const DAYS = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'];

/**
 * Monthly sales heatmap grid.
 */
const Heatmap = ({ data, title = 'Monthly Sales Heatmap' }) => {
    const getIntensity = (revenue, maxRevenue) => {
        if (!revenue || maxRevenue === 0) return 0;
        const ratio = revenue / maxRevenue;
        if (ratio > 0.8) return 5;
        if (ratio > 0.6) return 4;
        if (ratio > 0.4) return 3;
        if (ratio > 0.2) return 2;
        if (ratio > 0) return 1;
        return 0;
    };

    const maxRevenue = Math.max(...data.map((d) => d.revenue || 0), 1);

    // Build a 5-week × 7-day grid
    const firstWeekday = data.length > 0 ? data[0].weekday : 0;
    const cells = [];

    // Pad beginning
    for (let i = 0; i < firstWeekday; i++) {
        cells.push({ empty: true });
    }

    data.forEach((d) => {
        cells.push({
            day: d.day,
            revenue: d.revenue,
            units: d.units,
            intensity: getIntensity(d.revenue, maxRevenue),
        });
    });

    return (
        <div className="glass-card half-width animate-in delay-3">
            <div className="card-title">{title}</div>
            <div className="heatmap-labels">
                {DAYS.map((day) => (
                    <span key={day}>{day}</span>
                ))}
            </div>
            <div className="heatmap-grid">
                {cells.map((cell, idx) => (
                    <div
                        key={idx}
                        className={`heatmap-cell ${cell.empty ? '' : `intensity-${cell.intensity}`}`}
                        title={cell.empty ? '' : `Day ${cell.day}: $${cell.revenue?.toLocaleString()} (${cell.units} units)`}
                    >
                        {!cell.empty && cell.day}
                    </div>
                ))}
            </div>
        </div>
    );
};

export default Heatmap;
