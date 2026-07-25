import { TrendingUp, TrendingDown } from 'lucide-react'

export default function SHAPChart({ explanation }) {
  if (!explanation) return null

  const allContribs = explanation.all_contributions || []
  const maxImpact = Math.max(...allContribs.map(c => Math.abs(c.impact)), 0.01)

  return (
    <div className="shap-section">
      <h4>
        <TrendingUp size={18} />
        Explainability — Feature Attribution
        <span className="shap-method">{explanation.method}</span>
      </h4>

      <div className="shap-summary">{explanation.summary}</div>

      <div className="shap-chart">
        <div className="shap-chart-header">
          <span className="shap-col feature">Feature</span>
          <span className="shap-col direction">Direction</span>
          <span className="shap-col bar">Impact</span>
          <span className="shap-col value">Value</span>
          <span className="shap-col pct">%</span>
        </div>

        {allContribs.slice(0, 15).map((c, i) => {
          const barWidth = (Math.abs(c.impact) / maxImpact) * 100
          const isPositive = c.direction === 'positive'
          return (
            <div key={i} className={`shap-row ${c.direction}`}>
              <span className="shap-col feature">{c.feature.replace(/_/g, ' ')}</span>
              <span className="shap-col direction">
                {isPositive ? <TrendingUp size={14} color="#d9435f" /> : <TrendingDown size={14} color="#36b9ab" />}
              </span>
              <span className="shap-col bar">
                <div className="shap-bar-bg">
                  <div
                    className={`shap-bar-fill ${isPositive ? 'positive' : 'negative'}`}
                    style={{ width: `${barWidth}%` }}
                  />
                </div>
              </span>
              <span className="shap-col value">{typeof c.value === 'number' ? c.value.toFixed(3) : c.value}</span>
              <span className="shap-col pct" style={{ color: isPositive ? '#d9435f' : '#36b9ab' }}>
                {isPositive ? '+' : ''}{c.percentage?.toFixed(1)}%
              </span>
            </div>
          )
        })}
      </div>

      <div className="shap-explanations">
        {explanation.top_positive_contributors?.slice(0, 3).map((c, i) => (
          <div key={i} className="shap-explanation positive">
            <span className="shap-ex-icon">+</span>
            <span>{c.explanation}</span>
          </div>
        ))}
        {explanation.top_negative_contributors?.slice(0, 2).map((c, i) => (
          <div key={i} className="shap-explanation negative">
            <span className="shap-ex-icon">-</span>
            <span>{c.explanation}</span>
          </div>
        ))}
      </div>

      <p className="shap-note">{explanation.note}</p>
    </div>
  )
}
