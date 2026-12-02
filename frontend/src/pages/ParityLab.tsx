import { useEffect, useState } from 'react'
import { api } from '../services/api'
import { Badge, Card, Empty, ErrorBox, statusKind } from '../components/ui'
import { useWorkflow } from '../hooks/useWorkflow'

export default function ParityLab() {
  const wf = useWorkflow()
  const [runs, setRuns] = useState<any[]>([])
  const [defects, setDefects] = useState<any[]>([])

  const load = async () => {
    if (!wf.workflowId) return
    const [t, d] = await Promise.all([api.testRuns(wf.workflowId), api.defects(wf.workflowId)])
    setRuns(t.test_runs ?? [])
    setDefects(d.defects ?? [])
  }
  useEffect(() => { load() }, [wf.workflowId, wf.workflow?.stage]) // eslint-disable-line

  const runValidation = async () => {
    const res = await wf.runStage('validation')
    if (!res?.blocked) await load()
  }

  const latest = runs[runs.length - 1]
  if (!wf.workflowId) {
    return <Card title="Parity & Assurance Lab"><Empty text="Load the demo scenario from the Dashboard first." /></Card>
  }
  return (
    <>
      <div className="page-head">
        <div>
          <h1>Parity &amp; Assurance Lab</h1>
          <p>Boundary, regression, data-parity and performance checks comparing the deterministic legacy baseline with the proposed modern implementation. Results are computed, never hardcoded.</p>
        </div>
        <button onClick={runValidation} disabled={wf.loading}>Run Validation Agent</button>
      </div>
      <ErrorBox text={wf.error} />

      {!latest ? <Empty text="No test runs yet. Generate the implementation in the Modernization Workspace, then run validation." /> : (
        <>
          <Card title={`Latest run ${latest.run_id} — ${latest.status.toUpperCase()}`}
            action={<Badge kind={statusKind(latest.status)}>{latest.passed} passed / {latest.failed} failed</Badge>}>
            <h3>Boundary &amp; functional cases</h3>
            <table>
              <thead><tr><th>Case</th><th>Qty</th><th>Unit</th><th>Legacy ref</th><th>Modern</th><th>Expected</th><th>Result</th></tr></thead>
              <tbody>
                {latest.cases.filter((c: any) => c.case_id.startsWith('TEST')).map((c: any) => (
                  <tr key={c.case_id} style={{ background: c.passed ? undefined : 'var(--red-soft)' }}>
                    <td><b className="mono">{c.case_id}</b><br />{c.name}</td>
                    <td>{c.quantity}</td>
                    <td className="mono">₹{c.unit_price}</td>
                    <td className="mono">{c.expected_legacy}</td>
                    <td className="mono">{c.actual_modern}</td>
                    <td className="mono">{c.expected_modern}</td>
                    <td><Badge kind={c.passed ? 'ok' : 'bad'}>{c.passed ? 'PASS' : 'FAIL'}</Badge></td>
                  </tr>
                ))}
              </tbody>
            </table>
            {latest.cases.some((c: any) => !c.passed) && (
              <div className="mt"><h3>Failure details</h3>
                {latest.cases.filter((c: any) => !c.passed).map((c: any) => (
                  <p key={c.case_id} className="mono">{c.case_id}: {c.detail}</p>
                ))}
              </div>
            )}
            <h3 className="mt">Regression sweep</h3>
            <p className="note">
              {latest.cases.filter((c: any) => c.case_id.startsWith('REG')).length} randomized scenarios executed
              ({latest.cases.filter((c: any) => c.case_id.startsWith('REG') && c.passed).length} passed).
            </p>
            <h3>Data parity (synthetic pilot dataset)</h3>
            <table>
              <tbody>
                <tr><td>Records</td><td className="mono">{latest.report.data_parity.record_count}</td></tr>
                <tr><td>Key-field mismatches</td><td className="mono">{latest.report.data_parity.key_field_mismatches}</td></tr>
                <tr><td>Legacy aggregate</td><td className="mono">₹{latest.report.data_parity.legacy_aggregate}</td></tr>
                <tr><td>Modern aggregate</td><td className="mono">₹{latest.report.data_parity.modern_aggregate}</td></tr>
                <tr><td>Variance</td><td className="mono">{latest.report.data_parity.aggregate_variance}</td></tr>
                <tr><td>Reconciled</td><td><Badge kind={latest.report.data_parity.reconciled ? 'ok' : 'bad'}>{String(latest.report.data_parity.reconciled)}</Badge></td></tr>
                <tr><td>Performance</td><td className="mono">{latest.report.performance.operations} ops in {latest.report.performance.total_ms} ms ({latest.report.performance.avg_ms_per_call} ms/op)</td></tr>
              </tbody>
            </table>
            <p className="note">Prototype benchmark only — not a production SLA measurement.</p>
          </Card>

          {defects.length > 0 && (
            <Card title={`Defects (${defects.length})`}>
              <table>
                <thead><tr><th>ID</th><th>Case</th><th>Severity</th><th>Description</th><th>Status</th></tr></thead>
                <tbody>
                  {defects.map((d) => (
                    <tr key={d.defect_id}>
                      <td className="mono">{d.defect_id}</td><td className="mono">{d.test_case}</td>
                      <td><Badge kind={d.severity === 'critical' ? 'bad' : 'warn'}>{d.severity}</Badge></td>
                      <td>{d.description}</td><td><Badge kind={statusKind(d.status)}>{d.status}</Badge></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </Card>
          )}

          <Card title="Exportable test report">
            <p className="note">Download the full run as JSON for evidence storage.</p>
            <button className="secondary" onClick={() => {
              const blob = new Blob([JSON.stringify(latest, null, 2)], { type: 'application/json' })
              const url = URL.createObjectURL(blob)
              const a = document.createElement('a')
              a.href = url; a.download = `${latest.run_id}-report.json`; a.click()
              URL.revokeObjectURL(url)
            }}>Download {latest.run_id} report (JSON)</button>
          </Card>
        </>
      )}
    </>
  )
}
