import { useEffect, useState } from 'react'
import { api, type Metrics } from '../services/api'
import { Badge, Card, Empty, ErrorBox, Loading, statusKind } from '../components/ui'
import { useWorkflow } from '../hooks/useWorkflow'

export default function Dashboard() {
  const [metrics, setMetrics] = useState<Metrics | null>(null)
  const [err, setErr] = useState('')
  const [busy, setBusy] = useState(false)
  const wf = useWorkflow()

  const load = () => api.metrics().then(setMetrics).catch((e) => setErr(e?.detail ?? 'failed'))
  useEffect(() => { load() }, [wf.workflowId]) // eslint-disable-line

  const initDemo = async () => {
    setBusy(true)
    const res = await wf.initDemo()
    setBusy(false)
    if (res) { setErr(''); await load() }
  }
  const reset = async () => { setBusy(true); await wf.resetDemo(); setBusy(false); await load() }

  const m = metrics
  return (
    <>
      <div className="page-head">
        <div>
          <h1>Dashboard</h1>
          <p>Live platform metrics derived from the backend database — nothing here is hardcoded.</p>
        </div>
        <div className="row">
          <button onClick={initDemo} disabled={busy}>
            {busy ? 'Working…' : 'Load Demo Scenario'}
          </button>
          <button className="secondary" onClick={reset} disabled={busy}>Reset Demo</button>
        </div>
      </div>
      <ErrorBox text={wf.error || err} />
      {!m ? (
        busy ? <Loading /> : <Empty text="No metrics yet. Click “Load Demo Scenario” to initialize the synthetic legacy sample and run discovery + rule extraction." />
      ) : (
        <>
          <div className="grid metrics">
            <Metric label="Workflows" value={m.total_workflows} />
            <Metric label="Active" value={m.active_workflows} />
            <Metric label="Evidence" value={m.discovered_evidence} />
            <Metric label="Rules" value={m.extracted_rules} />
            <Metric label="Conflicts (open)" value={m.unresolved_conflicts} kind={m.unresolved_conflicts ? 'alert' : 'good'} />
            <Metric label="Approved specs" value={m.approved_specifications} />
            <Metric label="Changes" value={m.generated_changes} />
            <Metric label="Tests passed" value={m.tests_passed} kind="good" />
            <Metric label="Tests failed" value={m.tests_failed} kind={m.tests_failed ? 'alert' : 'good'} />
            <Metric label="Release ready" value={m.release_ready ? 'YES' : 'NO'} kind={m.release_ready ? 'good' : 'alert'} />
          </div>
          <Card title="Recent workflow activity" note="Workflow state comes from real backend state transitions.">
            {m.recent_workflows.length === 0 ? (
              <Empty text="No workflows yet." />
            ) : (
              <table>
                <thead><tr><th>Workflow</th><th>Name</th><th>Stage</th><th>Status</th><th>Updated</th></tr></thead>
                <tbody>
                  {m.recent_workflows.map((w) => (
                    <tr key={w.workflow_id}>
                      <td className="mono">{w.workflow_id}</td>
                      <td>{w.name}</td>
                      <td>{w.stage}</td>
                      <td><Badge kind={statusKind(w.status)}>{w.status}</Badge></td>
                      <td className="note">{new Date(w.updated_at).toLocaleString()}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </Card>
        </>
      )}
    </>
  )
}

function Metric({ label, value, kind }: { label: string; value: any; kind?: 'good' | 'alert' }) {
  return (
    <div className={`metric ${kind ?? ''}`}>
      <div className="value">{value}</div>
      <div className="label">{label}</div>
    </div>
  )
}
