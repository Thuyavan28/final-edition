import { useEffect, useState } from 'react'
import { CheckCircle, Clock, Zap, SkipForward, AlertTriangle } from 'lucide-react'

const STAGE_ICONS = {
  rules_filter: Clock,
  model_scoring: AlertTriangle,
  quantum_shadow: Zap,
  risk_fusion: AlertTriangle,
  decision: CheckCircle,
  investigation: CheckCircle,
}

const STAGE_COLORS = {
  completed: '#36b9ab',
  invoked: '#6758d7',
  skipped: '#9ca3af',
}

export default function PipelineAnimator({ steps }) {
  const [visibleSteps, setVisibleSteps] = useState([])

  useEffect(() => {
    setVisibleSteps([])
    if (!steps || steps.length === 0) return

    steps.forEach((step, index) => {
      setTimeout(() => {
        setVisibleSteps(prev => [...prev, step])
      }, index * 350)
    })
  }, [steps])

  if (!steps || steps.length === 0) return null

  return (
    <div className="pipeline-animator">
      <h4>Pipeline Execution Flow</h4>
      <div className="pipeline-flow">
        {steps.map((step, i) => {
          const Icon = STAGE_ICONS[step.stage] || Clock
          const color = STAGE_COLORS[step.status] || '#6b7280'
          const isVisible = visibleSteps.some(s => s.stage === step.stage)
          return (
            <div key={step.stage} className={`pipeline-step ${isVisible ? 'visible' : 'pending'} ${step.status}`}>
              {i > 0 && <div className={`pipeline-connector ${isVisible ? 'active' : ''}`} />}
              <div className="step-card" style={{ borderColor: isVisible ? color : '#e5e7eb' }}>
                <div className="step-header">
                  <div className="step-icon" style={{ background: isVisible ? color : '#e5e7eb' }}>
                    {step.status === 'skipped' ? <SkipForward size={16} color="#fff" /> : <Icon size={16} color="#fff" />}
                  </div>
                  <div className="step-info">
                    <strong>{step.name}</strong>
                    <span className="step-status" style={{ color }}>{step.status.toUpperCase()}</span>
                  </div>
                  <div className="step-timing">
                    <span className="timing-value">{step.ms}ms</span>
                  </div>
                </div>
                <p className="step-detail">{step.detail}</p>
                {step.model_scores && (
                  <div className="step-model-scores">
                    {Object.entries(step.model_scores).map(([name, score]) => (
                      <div key={name} className="mini-score">
                        <span>{name.replace(/_/g, ' ')}</span>
                        <div className="mini-bar-bg">
                          <div className="mini-bar-fill" style={{ width: `${(score || 0) * 100}%`, background: (score || 0) > 0.5 ? '#d9435f' : '#36b9ab' }} />
                        </div>
                        <span>{score !== null ? (score * 100).toFixed(1) + '%' : 'N/A'}</span>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>
          )
        })}
      </div>
    </div>
  )
}
