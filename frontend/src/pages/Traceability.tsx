import { useEffect, useState } from 'react'
import { api } from '../services/api'
import { Badge, Card, Empty, ErrorBox } from '../components/ui'
import { useWorkflow } from '../hooks/useWorkflow'

export default function Traceability() {
  const wf = useWorkflow()
  const [chains, setChains] = useState<any[]>([])

  useEffect(() => {
    if (wf.workflowId) api.traceability(wf.workflowId).then((r) => setChains(r.chains ?? []))
  }, [wf.workflowId, wf.workflow?.stage]) // eslint-disable-line

  if (!wf.workflowId) {
    return <Card title="Specification & Traceability Studio"><Empty text="Load the demo scenario from the Dashboard first." /></Card>
  }
  return (
    <>
      <div className="page-head">
        <div>
          <h1>Specification &amp; Traceability Studio</h1>
          <p>Source evidence → business rule → approval → specification → component → change → tests → governance. Missing links are shown explicitly.</p>
        </div>
      </div>
      <ErrorBox text={wf.error} />
      {chains.length === 0 ? <Empty text="No rules extracted yet." /> : chains.map((c) => (
        <Card key={c.rule_id} title={`${c.rule_id} — ${c.name}`}>
          <div className="spread mb0">
            <span>Status: <Badge kind={c.status === 'approved' ? 'ok' : c.status === 'conflicted' ? 'bad' : 'warn'}>{c.status}</Badge></span>
            {c.missing_links.length > 0
              ? <Badge kind="bad">Missing: {c.missing_links.join(', ')}</Badge>
              : <Badge kind="ok">Chain complete</Badge>}
          </div>
          <div className="chain mt">
            <div className="link"><b>Evidence</b>
              {c.evidence.length === 0 ? <span className="note"> — none</span> : (
                <ul>{c.evidence.map((e: any) => <li key={e.evidence_id} className="mono">{e.evidence_id} · {e.file} L{e.lines} ({e.kind})</li>)}</ul>
              )}
            </div>
            <div className="link"><b>Approval</b>
              {c.approval.length === 0 ? <span className="note"> — none (human approval required)</span> : (
                <ul>{c.approval.map((a: any) => <li key={a.approval_id} className="mono">{a.approval_id} · {a.decision} · {a.approver} · {new Date(a.created_at).toLocaleString()}</li>)}</ul>
              )}
            </div>
            <div className="link"><b>Specification</b>
              {c.specification.length === 0 ? <span className="note"> — none</span> :
                <ul>{c.specification.map((s: any) => <li key={s.spec_id} className="mono">{s.spec_id}</li>)}</ul>}
            </div>
            <div className="link"><b>Component</b>
              {c.component.length === 0 ? <span className="note"> — none</span> :
                <ul>{c.component.map((x: any) => <li key={x.comp_id} className="mono">{x.comp_id}</li>)}</ul>}
            </div>
            <div className="link"><b>Changes</b>
              {c.changes.length === 0 ? <span className="note"> — none</span> :
                <ul>{c.changes.map((x: any) => <li key={x.change_id} className="mono">{x.change_id} · branch {x.branch} · {x.status}</li>)}</ul>}
            </div>
            <div className="link"><b>Test results</b>
              {c.test_results.length === 0 ? <span className="note"> — not run</span> :
                <ul>{c.test_results.map((t: any) => <li key={t.run_id} className="mono">{t.run_id} · {t.status} · {t.passed} passed / {t.failed} failed</li>)}</ul>}
            </div>
            <div className="link"><b>Governance</b>
              {c.governance.length === 0 ? <span className="note"> — not evaluated</span> :
                <ul>{c.governance.map((g: any) => <li key={g.gov_id} className="mono">{g.gov_id} · release_ready={String(g.release_ready)}</li>)}</ul>}
            </div>
          </div>
        </Card>
      ))}
    </>
  )
}
