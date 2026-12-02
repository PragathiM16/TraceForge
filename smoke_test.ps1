$ErrorActionPreference = 'Stop'
$base = 'http://127.0.0.1:8000/api/v1'
$wf = (Invoke-RestMethod -Method Post "$base/demo/init").workflow_id
"workflow: $wf"
$apr = Invoke-RestMethod -Method Post "$base/workflows/$wf/approvals" -ContentType 'application/json' -Body '{"decision":"gt","rationale":"Finance confirmed bulk discount applies above 100 units.","approver":"Live Smoke Test"}'
"approval: $($apr.approval_id) spec: $($apr.spec_id)"
$arch = Invoke-RestMethod -Method Post "$base/workflows/$wf/architecture"
"architecture: $($arch.comp_id)"
$tr = Invoke-RestMethod -Method Post "$base/workflows/$wf/transformation" -ContentType 'application/json' -Body '{"defect_mode":"none"}'
"transformation: $($tr.change_id) branch $($tr.branch)"
$v = Invoke-RestMethod -Method Post "$base/workflows/$wf/validation"
"validation: $($v.status) passed=$($v.passed) failed=$($v.failed)"
$g = Invoke-RestMethod -Method Post "$base/workflows/$wf/governance"
"governance: release_ready=$($g.release_ready) missing=[$($g.missing -join '; ')]"
$r = Invoke-RestMethod -Method Post "$base/workflows/$wf/release-approval" -ContentType 'application/json' -Body '{"approver":"Live Smoke Test","rationale":"All checks passed in live smoke run."}'
"release approval: approved=$($r.approved)"
$state = Invoke-RestMethod "$base/workflows/$wf"
"final stage: $($state.stage) status: $($state.status)"
$m = Invoke-RestMethod "$base/dashboard/metrics"
"metrics: wf=$($m.total_workflows) evidence=$($m.discovered_evidence) rules=$($m.extracted_rules) specs=$($m.approved_specifications) testsPassed=$($m.tests_passed) testsFailed=$($m.tests_failed) releaseReady=$($m.release_ready)"
