import { useCallback, useEffect, useState } from 'react'
import { api, type Workflow } from '../services/api'

export function useWorkflow() {
  const [workflowId, setWorkflowId] = useState<string | null>(null)
  const [workflow, setWorkflow] = useState<Workflow | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const refresh = useCallback(async (id?: string | null) => {
    const target = id ?? workflowId
    if (!target) return
    try {
      const wf = await api.getWorkflow(target)
      setWorkflow(wf)
      setError('')
    } catch (e: any) {
      setError(e?.detail ?? 'failed to load workflow')
    }
  }, [workflowId])

  useEffect(() => {
    // find the latest workflow if any
    api.listWorkflows().then((r) => {
      if (r.workflows.length > 0) {
        setWorkflowId(r.workflows[0].workflow_id)
      }
    }).catch(() => {})
  }, [])

  useEffect(() => {
    if (workflowId) refresh(workflowId)
  }, [workflowId]) // eslint-disable-line

  const initDemo = async () => {
    setLoading(true)
    setError('')
    try {
      const res = await api.initDemo()
      setWorkflowId(res.workflow_id)
      await refresh(res.workflow_id)
      return res
    } catch (e: any) {
      setError(e?.detail ?? 'demo initialization failed')
      return null
    } finally {
      setLoading(false)
    }
  }

  const resetDemo = async () => {
    setLoading(true)
    try {
      await api.resetDemo()
      setWorkflowId(null)
      setWorkflow(null)
    } finally {
      setLoading(false)
    }
  }

  const runStage = async (stage: string, body?: any) => {
    if (!workflowId) return { error: 'no workflow' }
    setLoading(true)
    setError('')
    try {
      const res = await api.runStage(workflowId, stage, body)
      await refresh(workflowId)
      return res
    } catch (e: any) {
      const reasons = e?.reasons ?? [e?.detail ?? 'stage failed']
      setError(reasons.join(' '))
      return { blocked: true, reasons }
    } finally {
      setLoading(false)
    }
  }

  return { workflowId, workflow, loading, error, setError, initDemo, resetDemo, runStage, refresh }
}
