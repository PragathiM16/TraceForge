import type { ReactNode } from 'react'

export function Badge({ kind, children }: { kind: 'ok' | 'bad' | 'warn' | 'info' | 'neutral'; children: ReactNode }) {
  return <span className={`badge ${kind}`}><span className="dot" />{children}</span>
}

export function statusKind(status: string): 'ok' | 'bad' | 'warn' | 'info' | 'neutral' {
  const s = status.toLowerCase()
  if (['approved', 'passed', 'resolved', 'ok', 'succeeded', 'completed', 'ready', 'reconciled'].some((k) => s.includes(k))) return 'ok'
  if (['failed', 'blocked', 'unresolved', 'open', 'error', 'conflicted'].some((k) => s.includes(k))) return 'bad'
  if (['pending', 'candidate', 'awaiting', 'not_executed', 'proposed'].some((k) => s.includes(k))) return 'warn'
  if (['in_progress', 'running'].some((k) => s.includes(k))) return 'info'
  return 'neutral'
}

export function Card({ title, action, children, note }: { title?: string; action?: ReactNode; children: ReactNode; note?: string }) {
  return (
    <div className="card">
      {(title || action) && (
        <div className="spread mb0">
          {title && <h2>{title}</h2>}
          {action}
        </div>
      )}
      {children}
      {note && <p className="note mt">{note}</p>}
    </div>
  )
}

export function Loading({ label = 'Loading…' }) {
  return <div className="loading">{label}</div>
}

export function Empty({ text }: { text: string }) {
  return <div className="empty">{text}</div>
}

export function ErrorBox({ text }: { text: string }) {
  if (!text) return null
  return <div className="error-box">⚠ {text}</div>
}

export function InfoBox({ text }: { text: string }) {
  if (!text) return null
  return <div className="info-box">{text}</div>
}
