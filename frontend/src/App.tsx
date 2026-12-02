import { Routes, Route, Navigate } from 'react-router-dom'
import AppLayout from './layouts/AppLayout'
import Welcome from './pages/Welcome'
import Dashboard from './pages/Dashboard'
import Explorer from './pages/Explorer'
import Rules from './pages/Rules'
import Agents from './pages/Agents'
import Traceability from './pages/Traceability'
import Workspace from './pages/Workspace'
import ParityLab from './pages/ParityLab'
import Governance from './pages/Governance'

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<Welcome />} />
      <Route element={<AppLayout />}>
        <Route path="/dashboard" element={<Dashboard />} />
        <Route path="/explorer" element={<Explorer />} />
        <Route path="/rules" element={<Rules />} />
        <Route path="/agents" element={<Agents />} />
        <Route path="/traceability" element={<Traceability />} />
        <Route path="/workspace" element={<Workspace />} />
        <Route path="/parity" element={<ParityLab />} />
        <Route path="/governance" element={<Governance />} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}
