import React from 'react';

/**
 * Metric KPI Card with icon, value, label and change indicator.
 */
const MetricCard = ({ icon, label, value, change, changeType, color = 'blue', delay = 0 }) => {
    return (
        <div className={`metric-card animate-in delay-${delay}`}>
            <div className={`metric-icon ${color}`}>
                {icon}
            </div>
            <div className="metric-label">{label}</div>
            <div className="metric-value">{value}</div>
            {change !== undefined && (
                <span className={`metric-change ${changeType === 'positive' ? 'positive' : 'negative'}`}>
                    {changeType === 'positive' ? '↑' : '↓'} {Math.abs(change)}%
                </span>
            )}
        </div>
    );
};

export default MetricCard;
