param(
  [string]$Url = "https://example.com"
)
$body = @{ url = $Url } | ConvertTo-Json
$resp = Invoke-RestMethod -Method Post -Uri "http://localhost:3001/api/scans" -ContentType "application/json" -Body $body
Write-Host "Scan created:" $resp.scanId
for ($i=0; $i -lt 30; $i++) {
  Start-Sleep -Seconds 2
  $r = Invoke-RestMethod -Method Get -Uri "http://localhost:3001/api/scans/$($resp.scanId)"
  Write-Host "Status:" $r.status
  if ($r.status -in @("completed","failed")) {
    $r | ConvertTo-Json -Depth 8
    break
  }
}
