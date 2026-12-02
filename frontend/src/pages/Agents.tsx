import { useEffect, useState } from 'react'
import { api } from '../services/api'
import { Badge, Card, Empty, ErrorBox, statusKind } from '../components/ui'
import { useWorkflow } from '../hooks/useWorkflow'

export default function Agents() {
  const wf = useWorkflow()
  const [agents, setAgents] = useState<any[]>([])

  const load = () => api.agents().then((r) => setAgents(r.agents ?? [])).catch(() => {})
  useEffect(() => { load() }, [wf.workflowId]) // eslint-disable-line

  return (
    <>
      <div className="page-head">
        <div>
          <h1>Agent Orchestration Centre</h1>
          <p>Six specialized agents under a central state-machine orchestrator. Status and history come from real agent-run records — no fabricated activity.</p>
        </div>
      </div>
      <ErrorBox text={wf.error} />
      {agents.length === 0 ? <Empty text="No agents have executed yet. Load the demo scenario first." /> : agents.map((a) => (
        <Card key={a.key} title={a.name}>
          <div className="spread mb0">
            <span><Badge kind={statusKind(a.current_status)}>{a.current_status}</Badge></span>
            <span className="note">Executions: {a.execution_count}</span>
          </div>
          <p>{a.responsibility}</p>
          <h3>Permissions</h3>
          <ul className="kv">{a.permissions.map((p: string) => <li key={p}>{p}</li>)}</ul>
          {a.last_execution ? (
            <div className="mt">
              <h3>Last execution</h3>
              <table>
                <tbody>
                  <tr><td>Started</td><td className="mono">{new Date(a.last_execution.started_at).toLocaleString()}</td></tr>
                  <tr><td>Finished</td><td className="mono">{a.last_execution.finished_at ? new Date(a.last_execution.finished_at).toLocaleString() : '—'}</td></tr>
                  <tr><td>Input</td><td className="mono">{a.last_execution.input || '—'}</td></tr>
                  <tr><td>Output</td><td className="mono">{a.last_execution.output || '—'}</td></tr>
                  <tr><td>Error</td><td className="mono">{a.last_execution.error || '—'}</td></tr>
                </tbody>
              </table>
            </div>
          ) : <p className="note">Not yet executed in the current workflow.</p>}
        </Card>
      ))}
      {wf.workflow && (
        <Card title={`Workflow ${wf.workflow.workflow_id} — execution history`}>
          <div className="spread mb0">
            <span>Stage: <b>{wf.workflow.stage}</b></span>
            <span><Badge kind={statusKind(wf.workflow.status)}>{wf.workflow.status}</Badge></span>
          </div>
          {wf.workflow.blocked_reason && <div className="error-box">Policy: {wf.workflow.blocked_reason}</div>}
          <table>
            <thead><tr><th>Agent</th><th>Status</th><th>Started</th><th>Output</th></tr></thead>
            <tbody>
              {wf.workflow.agent_runs.map((r, i) => (
                <tr key={i}>
                  <td>{r.agent}</td>
                  <td><Badge kind={statusKind(r.status)}>{r.status}</Badge></td>
                  <td className="note">{new Date(r.started_at).toLocaleTimeString()}</td>
                  <td className="mono">{r.output_ref || r.error}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
      )}
    </>
  )
}
