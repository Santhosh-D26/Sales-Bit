import React from 'react';

/**
 * Forecast accuracy card with visual progress meter.
 */
const ForecastAccuracy = ({ models, title = 'Forecast Accuracy' }) => {
    const getAccuracyClass = (mape) => {
        if (mape === null || mape === undefined) return 'medium';
        const accuracy = 100 - mape;
        if (accuracy >= 90) return 'high';
        if (accuracy >= 70) return 'medium';
        return 'low';
    };

    const getAccuracyLabel = (mape) => {
        if (mape === null || mape === undefined) return 'N/A';
        return `${(100 - mape).toFixed(1)}%`;
    };

    return (
        <div className="glass-card full-width animate-in delay-4">
            <div className="card-title">{title}</div>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(250px, 1fr))', gap: '1.5rem' }}>
                {models.map((model) => {
                    const accuracy = model.mape !== null ? 100 - model.mape : 0;
                    const accuracyClass = getAccuracyClass(model.mape);

                    return (
                        <div
                            key={model.model_name}
                            style={{
                                background: 'rgba(255,255,255,0.03)',
                                borderRadius: '12px',
                                padding: '1.25rem',
                                border: '1px solid rgba(255,255,255,0.06)',
                            }}
                        >
                            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.5rem' }}>
                                <span style={{ fontWeight: 700, textTransform: 'uppercase', fontSize: '0.85rem', letterSpacing: '0.05em' }}>
                                    {model.model_name}
                                </span>
                                <span style={{ fontSize: '0.75rem', color: 'rgba(255,255,255,0.4)' }}>
                                    v{model.version}
                                </span>
                            </div>

                            <div style={{ fontSize: '1.8rem', fontWeight: 800, marginBottom: '0.25rem' }}>
                                {getAccuracyLabel(model.mape)}
                            </div>

                            <div className="accuracy-meter">
                                <div
                                    className={`fill ${accuracyClass}`}
                                    style={{ width: `${Math.max(accuracy, 0)}%` }}
                                />
                            </div>

                            <div style={{
                                display: 'grid',
                                gridTemplateColumns: '1fr 1fr 1fr',
                                gap: '0.75rem',
                                marginTop: '1rem',
                                fontSize: '0.75rem',
                            }}>
                                <div>
                                    <div style={{ color: 'rgba(255,255,255,0.4)' }}>MAE</div>
                                    <div style={{ fontWeight: 600 }}>{model.mae?.toFixed(2) ?? 'N/A'}</div>
                                </div>
                                <div>
                                    <div style={{ color: 'rgba(255,255,255,0.4)' }}>RMSE</div>
                                    <div style={{ fontWeight: 600 }}>{model.rmse?.toFixed(2) ?? 'N/A'}</div>
                                </div>
                                <div>
                                    <div style={{ color: 'rgba(255,255,255,0.4)' }}>MAPE</div>
                                    <div style={{ fontWeight: 600 }}>{model.mape?.toFixed(2) ?? 'N/A'}%</div>
                                </div>
                            </div>
                        </div>
                    );
                })}
            </div>
        </div>
    );
};

export default ForecastAccuracy;
