import { useEffect, useState } from 'react'
import { api } from '../services/api'
import { Badge, Card, Empty, ErrorBox, Loading } from '../components/ui'
import { useWorkflow } from '../hooks/useWorkflow'

export default function Explorer() {
  const wf = useWorkflow()
  const [files, setFiles] = useState<any[]>([])
  const [evidence, setEvidence] = useState<any[]>([])
  const [selected, setSelected] = useState<any>(null)
  const [detail, setDetail] = useState<any>(null)
  const [uploadMsg, setUploadMsg] = useState('')

  const load = async () => {
    if (!wf.workflowId) return
    const [f, e] = await Promise.all([api.files(wf.workflowId), api.evidence(wf.workflowId)])
    setFiles(f.files ?? [])
    setEvidence(e.evidence ?? [])
  }
  useEffect(() => { load() }, [wf.workflowId]) // eslint-disable-line

  const openFile = async (path: string) => {
    setSelected(path)
    const d = await api.fileContent(wf.workflowId!, path)
    setDetail(d)
  }

  const upload = async (file: File) => {
    setUploadMsg('')
    try {
      const r = await api.upload(wf.workflowId!, file)
      setUploadMsg(`Uploaded ${r.uploaded}. Run discovery again to analyse it.`)
      await load()
    } catch (e: any) {
      setUploadMsg('')
      wf.setError(typeof e?.detail === 'string' ? e.detail : 'upload failed')
    }
  }

  const runDiscovery = async () => {
    const res = await wf.runStage('discovery')
    if (!res?.blocked) { await load(); setUploadMsg('') }
  }

  if (!wf.workflowId) {
    return (
      <Card title="Legacy Repository Explorer">
        <Empty text="No workflow loaded. Go to the Dashboard and click “Load Demo Scenario” first." />
      </Card>
    )
  }

  return (
    <>
      <div className="page-head">
        <div>
          <h1>Legacy Repository Explorer</h1>
          <p>Synthetic legacy order-management sample (illustrative, not real company source) with evidence IDs and line references.</p>
        </div>
        <div className="row">
          <label className="secondary" style={{ border: '1px solid var(--border)', padding: '9px 16px', borderRadius: 8, cursor: 'pointer' }}>
            ⬆ Upload source file
            <input type="file" hidden accept=".py,.sql,.ini,.cfg,.txt,.json"
              onChange={(e) => e.target.files?.[0] && upload(e.target.files[0])} />
          </label>
          <button onClick={runDiscovery} disabled={wf.loading}>Run Discovery</button>
        </div>
      </div>
      <ErrorBox text={wf.error} />
      {uploadMsg && <div className="info-box">{uploadMsg}</div>}
      <div className="grid two">
        <Card title={`Source inventory (${files.length})`}>
          {files.length === 0 ? <Empty text="No files ingested." /> : (
            <table>
              <thead><tr><th>Path</th><th>Language</th><th>Size</th><th>Origin</th></tr></thead>
              <tbody>
                {files.map((f) => (
                  <tr key={f.path} style={{ cursor: 'pointer' }} onClick={() => openFile(f.path)}>
                    <td className="mono">{f.path}</td>
                    <td>{f.language}</td>
                    <td>{f.size_bytes} B</td>
                    <td><Badge kind={f.origin === 'demo' ? 'info' : 'neutral'}>{f.origin}</Badge></td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
          {detail && (
            <div className="mt">
              <h3>{detail.path}</h3>
              <pre className="code">{detail.content}</pre>
            </div>
          )}
        </Card>
        <Card title={`Evidence records (${evidence.length})`} note="Every record carries a stable evidence ID, file and line references.">
          {evidence.length === 0 ? <Empty text="Run discovery to extract evidence." /> : (
            <table>
              <thead><tr><th>ID</th><th>Source</th><th>Kind</th><th>Description</th></tr></thead>
              <tbody>
                {evidence.map((e) => (
                  <tr key={e.evidence_id} title={e.excerpt}>
                    <td className="mono">{e.evidence_id}</td>
                    <td className="mono">{e.file_path}<br />L{e.start_line}–{e.end_line}</td>
                    <td>{e.kind}</td>
                    <td>{e.description}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </Card>
      </div>
    </>
  )
}
