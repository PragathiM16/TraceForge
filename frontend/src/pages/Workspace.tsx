import { useEffect, useState } from 'react'
import { api } from '../services/api'
import { Badge, Card, Empty, ErrorBox, InfoBox, statusKind } from '../components/ui'
import { useWorkflow } from '../hooks/useWorkflow'

export default function Workspace() {
  const wf = useWorkflow()
  const [spec, setSpec] = useState<any>(null)
  const [component, setComponent] = useState<any>(null)
  const [changes, setChanges] = useState<any[]>([])
  const [defectMode, setDefectMode] = useState('none')
  const [note, setNote] = useState('')

  const load = async () => {
    if (!wf.workflowId) return
    try { const s = await api.spec(wf.workflowId); setSpec(s) } catch { setSpec(null) }
    try { const c = await api.component(wf.workflowId); setComponent(c) } catch { setComponent(null) }
    const ch = await api.changes(wf.workflowId)
    setChanges(ch.changes ?? [])
  }
  useEffect(() => { load() }, [wf.workflowId, wf.workflow?.stage]) // eslint-disable-line

  const runArchitecture = async () => {
    const res = await wf.runStage('architecture')
    if (!res?.blocked) { await load(); setNote('Target architecture proposed.') }
  }
  const runTransformation = async () => {
    const res = await wf.runStage('transformation', { defect_mode: defectMode })
    if (!res?.blocked) { await load(); setNote(`Change ${res.change_id} generated on branch ${res.branch}.`) }
  }

  if (!wf.workflowId) {
    return <Card title="Modernization Workspace"><Empty text="Load the demo scenario from the Dashboard first." /></Card>
  }
  const change = changes[changes.length - 1]
  return (
    <>
      <div className="page-head">
        <div>
          <h1>Modernization Workspace</h1>
          <p>Approved specification → target architecture → proposed pricing implementation (versioned change artifact, isolated workspace).</p>
        </div>
      </div>
      <ErrorBox text={wf.error} />
      {note && <InfoBox text={note} />}

      <div className="grid two">
        <Card title="Approved specification" note="Generated only after accountable human approval of the critical rule.">
          {!spec ? <Empty text="No specification yet. Approve the conflicting rule in Business Rules first." /> : (
            <div>
              <div className="spread mb0"><span className="mono">{spec.spec_id}</span><Badge kind="ok">approved · v{spec.version}</Badge></div>
              <table className="mt">
                <tbody>
                  <tr><td><b>Inputs</b></td><td className="mono">{spec.body.inputs.join(', ')}</td></tr>
                  <tr><td><b>Gross</b></td><td className="mono">{spec.body.gross_amount}</td></tr>
                  <tr><td><b>Discount</b></td><td className="mono">{spec.body.discount.rate * 100}% when {spec.body.discount.condition}</td></tr>
                  <tr><td><b>Final</b></td><td className="mono">{spec.body.final_amount} · rounding: {spec.body.rounding}</td></tr>
                  <tr><td><b>Example</b></td><td className="mono">₹{spec.body.example.gross} gross − ₹{spec.body.example.discount} discount = ₹{spec.body.example.final} (unit ₹{spec.body.example.unit_price} × {spec.body.example.quantity})</td></tr>
                  <tr><td><b>Approval</b></td><td className="mono">{spec.approval_id} ← rule {spec.rule_id}</td></tr>
                </tbody>
              </table>
            </div>
          )}
        </Card>
        <Card title="Target architecture" action={<button onClick={runArchitecture} disabled={wf.loading || !spec}>Propose architecture</button>}
          note="Only the pricing module is a working slice; other modules are documented boundaries (Strangler Fig).">
          {!component ? <Empty text={spec ? 'Run the Architecture Agent.' : 'Requires an approved specification first.'} /> : (
            <div>
              <div className="spread mb0"><span className="mono">{component.comp_id}</span><b>{component.name}</b></div>
              <h3 className="mt">API contract</h3>
              <pre className="code">{JSON.stringify(component.detail.api_contract, null, 2)}</pre>
              <h3 className="mt">Dependencies</h3>
              <p className="note">{(component.detail.dependencies ?? []).join(' · ')}</p>
              <p className="note">{component.detail.other_boundaries}</p>
              <p className="note">Migration: {component.detail.migration}</p>
            </div>
          )}
        </Card>
      </div>

      <Card title="Proposed implementation"
        action={
          <div className="row">
            <select value={defectMode} onChange={(e) => setDefectMode(e.target.value)} className="field" style={{ width: 'auto' }}>
              <option value="none">Normal generation</option>
              <option value="operator_mismatch">Inject deliberate defect (≥ vs &gt;)</option>
            </select>
            <button onClick={runTransformation} disabled={wf.loading || !spec}>Generate implementation</button>
          </div>
        }
        note="Generated code uses Python Decimal. The deliberate-defect mode exists so evaluators can observe a failed parity test and a blocked release.">
        {!change ? <Empty text={spec ? 'Generate the proposed pricing implementation.' : 'Requires an approved specification.'} /> : (
          <div>
            <div className="spread mb0">
              <span><b className="mono">{change.change_id}</b> · branch <span className="mono">{change.branch}</span></span>
              <span className="row">
                <Badge kind={statusKind(change.status)}>{change.status}</Badge>
                <Badge kind={change.defect_mode === 'none' ? 'ok' : 'bad'}>{change.defect_mode === 'none' ? 'clean' : 'defect injected'}</Badge>
                <Badge kind="warn">{change.review_status}</Badge>
              </span>
            </div>
            <p>{change.summary}</p>
            <h3>Generated code</h3>
            <pre className="code">{change.code}</pre>
            <p className="note">Human review is recorded via the approval and release-gate flow. Failed validation opens a critical defect and blocks release.</p>
          </div>
        )}
      </Card>
    </>
  )
}
