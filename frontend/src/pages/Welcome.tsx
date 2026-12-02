import { useNavigate } from 'react-router-dom'

export default function Welcome() {
  const nav = useNavigate()
  return (
    <div className="welcome">
      <div className="box">
        <div className="logo">Trace<span>Forge</span></div>
        <div className="tagline">From Legacy Intelligence to Verified Transformation.</div>
        <p>
          <b>TraceForge — Agentic Legacy Modernization &amp; Assurance Platform.</b> An
          evidence-driven, multi-agent platform that demonstrates how a business-critical
          legacy order-management application can be understood and modernized without
          losing business rules, financial accuracy, data integrity or operational continuity.
        </p>
        <p>This prototype demonstrates one complete modernization journey for the <b>order-pricing module</b>:</p>
        <ul>
          <li>Six specialized agents under a central, state-machine orchestrator</li>
          <li>A deterministic policy engine — AI artifacts are hypotheses until verified and human-approved</li>
          <li>Conflict detection (&gt; vs ≥) that blocks transformation until a human resolves it</li>
          <li>Legacy-vs-modern parity with Decimal-precise financial tests and full traceability</li>
        </ul>
        <p className="note">
          All legacy sources are clearly-labeled synthetic samples; no production system is
          connected. Deterministic local mode — no API keys required.
        </p>
        <button onClick={() => nav('/dashboard')} style={{ marginTop: 18, padding: '12px 28px', fontSize: 15 }}>
          Enter Dashboard →
        </button>
        <div className="hint">
          Start with “Load Demo Scenario” on the Dashboard, then follow the numbered demo walkthrough in the README.
        </div>
      </div>
    </div>
  )
}
