import { useEffect, useState } from 'react'
import { api } from '../services/api'
import { Badge, Card, Empty, ErrorBox, statusKind } from '../components/ui'
import { useWorkflow } from '../hooks/useWorkflow'

export default function Rules() {
  const wf = useWorkflow()
  const [rules, setRules] = useState<any[]>([])
  const [conflicts, setConflicts] = useState<any[]>([])
  const [evidence, setEvidence] = useState<any[]>([])
  const [showApprove, setShowApprove] = useState(false)
  const [decision, setDecision] = useState('gt')
  const [rationale, setRationale] = useState('')
  const [approver, setApprover] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [result, setResult] = useState<any>(null)

  const load = async () => {
    if (!wf.workflowId) return
    const [r, c, e] = await Promise.all([
      api.rules(wf.workflowId), api.conflicts(wf.workflowId), api.evidence(wf.workflowId),
    ])
    setRules(r.rules ?? [])
    setConflicts(c.conflicts ?? [])
    setEvidence(e.evidence ?? [])
  }
  useEffect(() => { load() }, [wf.workflowId]) // eslint-disable-line

  const submit = async () => {
    setSubmitting(true)
    try {
      const res = await api.approve(wf.workflowId!, { decision, rationale, approver })
      setResult(res)
      setShowApprove(false)
      await load()
      wf.refresh()
    } catch (e: any) {
      wf.setError(typeof e?.detail === 'string' ? e.detail : 'approval failed')
    } finally {
      setSubmitting(false)
    }
  }

  const runKnowledge = async () => {
    const res = await wf.runStage('knowledge')
    if (!res?.blocked) await load()
  }

  const conflict = conflicts.find((c: any) => c.status === 'unresolved')
  const evById = (id: string) => evidence.find((e: any) => e.evidence_id === id)

  if (!wf.workflowId) {
    return <Card title="Business Rule Intelligence"><Empty text="Load the demo scenario from the Dashboard first." /></Card>
  }
  return (
    <>
      <div className="page-head">
        <div>
          <h1>Business Rule Intelligence</h1>
          <p>Candidate rules, provenance, confidence (C = 0.30S + 0.30A + 0.25V + 0.15K) and conflict status. AI proposals are hypotheses; critical rules require accountable human approval.</p>
        </div>
        <button onClick={runKnowledge} disabled={wf.loading}>Run Knowledge Agent</button>
      </div>
      <ErrorBox text={wf.error} />

      {conflict && (
        <Card title="⚠ Unresolved critical conflict — transformation is blocked">
          <p>{conflict.description}</p>
          <div className="grid two mt">
            <div>
              <h3>Divergence</h3>
              <p>{conflict.divergence_point}</p>
              <h3>Financial impact</h3>
              <p className="mono">{conflict.financial_impact}</p>
              <h3>Evidence under comparison</h3>
              {conflict.evidence_ids?.map((id: string) => {
                const ev = evById(id)
                if (!ev) return null
                return (
                  <div key={id} className="link">
                    <b className="mono">{ev.evidence_id}</b> — <span className="mono">{ev.file_path} L{ev.start_line}</span>
                    <pre className="code small">{ev.excerpt}</pre>
                  </div>
                )
              })}
            </div>
            <div>
              <h3>Resolution</h3>
              <p className="note">
                The conflict cannot be resolved by AI. An accountable human must inspect both
                excerpts and select the approved interpretation.
              </p>
              <button onClick={() => setShowApprove(!showApprove)}>Open approval interface</button>
              {showApprove && (
                <div className="mt">
                  <div className="field">
                    <label>Approved interpretation</label>
                    <select value={decision} onChange={(e) => setDecision(e.target.value)}>
                      <option value="gt">quantity &gt; 100 — 10% discount strictly above 100 units (application layer, EVD evidence)</option>
                      <option value="gte">quantity ≥ 100 — 10% discount from 100 units (SQL procedure)</option>
                    </select>
                  </div>
                  <div className="field">
                    <label>Reviewer (approver identity/label)</label>
                    <input value={approver} onChange={(e) => setApprover(e.target.value)} placeholder="Name (Role), e.g. Priya Menon (Finance Systems Owner)" />
                  </div>
                  <div className="field">
                    <label>Approval rationale (required, min 10 chars)</label>
                    <textarea value={rationale} onChange={(e) => setRationale(e.target.value)}
                      placeholder="Why this interpretation is approved — business justification…" />
                  </div>
                  <button onClick={submit} disabled={submitting || rationale.trim().length < 10 || approver.trim().length < 2}>
                    {submitting ? 'Recording…' : 'Submit approval decision'}
                  </button>
                </div>
              )}
              {result && (
                <div className="info-box mt">
                  Approval <b className="mono">{result.approval_id}</b> recorded; specification <b className="mono">{result.spec_id}</b> generated.
                </div>
              )}
            </div>
          </div>
        </Card>
      )}

      <Card title={`Candidate business rules (${rules.length})`}>
        {rules.length === 0 ? <Empty text="Run the Knowledge Agent to extract candidate rules." /> : (
          <table>
            <thead><tr><th>Rule</th><th>Interpretation</th><th>Confidence</th><th>Band</th><th>Status</th><th>Evidence</th></tr></thead>
            <tbody>
              {rules.map((r) => (
                <tr key={r.rule_id}>
                  <td><b className="mono">{r.rule_id}</b><br />{r.name}</td>
                  <td className="mono">qty {r.operator} {r.threshold} → {Math.round((r.discount_rate ?? 0) * 100)}% off</td>
                  <td>{r.confidence?.toFixed(3)}</td>
                  <td><Badge kind={r.confidence_band === 'high' ? 'ok' : r.confidence_band === 'medium' ? 'warn' : 'bad'}>{r.confidence_band}</Badge></td>
                  <td><Badge kind={statusKind(r.status)}>{r.status}</Badge></td>
                  <td className="mono">{(r.evidence_ids ?? []).join(', ')}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
        {rules.some((r) => r.confidence_factors) && (
          <div className="mt">
            <h3>Confidence factors (heuristic index, not a calibrated probability)</h3>
            <table>
              <thead><tr><th>Rule</th><th>S (source)</th><th>A (agreement)</th><th>V (verification)</th><th>K (context)</th><th>C</th></tr></thead>
              <tbody>
                {rules.filter((r) => r.confidence_factors).map((r) => (
                  <tr key={r.rule_id}>
                    <td className="mono">{r.rule_id}</td>
                    <td>{r.confidence_factors.S_source_reliability}</td>
                    <td>{r.confidence_factors.A_agreement}</td>
                    <td>{r.confidence_factors.V_verification}</td>
                    <td>{r.confidence_factors.K_context_completeness}</td>
                    <td><b>{r.confidence_factors.score}</b></td>
                  </tr>
                ))}
              </tbody>
            </table>
            <p className="note">Conflicting evidence lowers A (agreement). Even a high-confidence critical rule requires human approval; the unresolved conflict blocks transformation regardless of score.</p>
          </div>
        )}
      </Card>
    </>
  )
}
