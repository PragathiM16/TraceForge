import { useEffect, useState } from 'react'
import { api } from '../services/api'
import { Badge, Card, Empty, ErrorBox, statusKind } from '../components/ui'
import { useWorkflow } from '../hooks/useWorkflow'

export default function Governance() {
  const wf = useWorkflow()
  const [records, setRecords] = useState<any[]>([])
  const [audit, setAudit] = useState<any[]>([])
  const [approver, setApprover] = useState('')
  const [rationale, setRationale] = useState('')
  const [msg, setMsg] = useState('')

  const load = async () => {
    if (!wf.workflowId) return
    const [g, a] = await Promise.all([
      api.governance(wf.workflowId).catch(() => ({ records: [] })),
      api.audit(),
    ])
    setRecords(g.records ?? [])
    setAudit(a.events ?? [])
  }
  useEffect(() => { load() }, [wf.workflowId, wf.workflow?.stage]) // eslint-disable-line

  const runGovernance = async () => {
    const res = await wf.runStage('governance')
    if (!res?.blocked) await load()
  }
  const approveRelease = async () => {
    setMsg('')
    try {
      const res = await api.releaseApprove(wf.workflowId!, { approver, rationale })
      setMsg(`Release approved. Workflow ${wf.workflowId} is RELEASE_READY.`)
      await load(); await wf.refresh()
    } catch (e: any) {
      const reasons = (e?.reasons ?? [typeof e?.detail === 'string' ? e.detail : 'rejected']).join(' ')
      setMsg(`Release blocked: ${reasons}`)
    }
  }

  const latest = records[0]
  if (!wf.workflowId) {
    return <Card title="Governance & Audit Centre"><Empty text="Load the demo scenario from the Dashboard first." /></Card>
  }
  return (
    <>
      <div className="page-head">
        <div>
          <h1>Governance &amp; Audit Centre</h1>
          <p>Policy checks, traceability completeness, validation status and release readiness. The release gate blocks while critical requirements are incomplete — agents cannot approve their own work or bypass human approval.</p>
        </div>
        <button onClick={runGovernance} disabled={wf.loading}>Run Governance Agent</button>
      </div>
      <ErrorBox text={wf.error} />
      {msg && <div className={msg.includes('blocked') ? 'error-box' : 'info-box'}>{msg}</div>}

      <Card title="Release readiness">
        {!latest ? <Empty text="Run the Governance Agent to evaluate policy compliance." /> : (
          <div>
            <div className="spread mb0">
              <span className="mono">{latest.gov_id} · {new Date(latest.created_at).toLocaleString()}</span>
              <Badge kind={latest.release_ready ? 'ok' : 'bad'}>{latest.release_ready ? 'RELEASE READY' : 'RELEASE BLOCKED'}</Badge>
            </div>
            <table className="mt">
              <thead><tr><th>Check</th><th>Status</th><th>Detail</th></tr></thead>
              <tbody>
                {latest.checks.map((c: any) => (
                  <tr key={c.name} style={{ background: c.passed ? undefined : 'var(--red-soft)' }}>
                    <td>{c.name}</td><td><Badge kind={c.passed ? 'ok' : 'bad'}>{c.passed ? 'PASS' : 'FAIL'}</Badge></td><td className="note">{c.detail}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            {latest.missing?.length > 0 && (
              <div className="error-box mt">Missing for release: {latest.missing.join(' · ')}</div>
            )}
            <div className="mt">
              <h3>Human release approval</h3>
              <div className="field"><label>Release approver</label>
                <input value={approver} onChange={(e) => setApprover(e.target.value)} placeholder="Name (Role), e.g. Arjun Rao (Release Manager)" /></div>
              <div className="field"><label>Rationale</label>
                <textarea value={rationale} onChange={(e) => setRationale(e.target.value)} placeholder="Release justification…" /></div>
              <button onClick={approveRelease} disabled={approver.trim().length < 2 || rationale.trim().length < 10}>Approve release</button>
              <p className="note">Enabled only with a complete name/rationale; the backend refuses the release while any gate check fails.</p>
            </div>
          </div>
        )}
      </Card>

      <Card title={`Audit events (${audit.length})`} note="Immutable append-only record of significant actions.">
        {audit.length === 0 ? <Empty text="No audit events yet." /> : (
          <table>
            <thead><tr><th>Time</th><th>Workflow</th><th>Actor</th><th>Action</th><th>Detail</th></tr></thead>
            <tbody>
              {audit.map((e, i) => (
                <tr key={i}>
                  <td className="note">{new Date(e.created_at).toLocaleString()}</td>
                  <td className="mono">{e.workflow_id}</td>
                  <td>{e.actor}</td>
                  <td><span className="mono">{e.action}</span></td>
                  <td className="note mono">{JSON.stringify(e.detail).slice(0, 140)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </Card>

      {wf.workflow && (
        <Card title="Current workflow state">
          <p>Stage: <b>{wf.workflow.stage}</b> · <Badge kind={statusKind(wf.workflow.status)}>{wf.workflow.status}</Badge></p>
          {wf.workflow.blocked_reason && <div className="error-box">{wf.workflow.blocked_reason}</div>}
        </Card>
      )}
    </>
  )
}
