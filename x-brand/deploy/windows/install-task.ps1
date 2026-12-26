# Starts x-brand automatically on Windows. Run once in PowerShell, inside the x-brand folder:
#   powershell -ExecutionPolicy Bypass -File deploy\windows\install-task.ps1
# Remove it again:  ... install-task.ps1 -Remove
param([switch]$Remove, [string]$DailyAt = '06:10')
$ErrorActionPreference = 'Stop'
$names = @{ Daily = 'x-brand daily'; Light = 'x-brand check' }   # own names, the Stationwalk task is not touched
if ($Remove) {
  foreach ($n in $names.Values) { Unregister-ScheduledTask -TaskName $n -Confirm:$false -ErrorAction SilentlyContinue }
  Write-Host 'x-brand no longer starts by itself. Posts that already wait in Buffer still go out.'
  exit
}
$root = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$node = (Get-Command node -ErrorAction Stop).Source
if ([version]((& $node --version).TrimStart('v')) -lt [version]'22.18.0') { throw 'Please install Node.js 22.18 or newer from https://nodejs.org' }
if (-not (Test-Path (Join-Path $root '.env'))) { throw 'The file .env is missing. Copy .env.example to .env and put your Buffer key there.' }
if (-not (Test-Path (Join-Path $root 'node_modules'))) { throw 'Please run "npm ci" first.' }

function New-Action([string]$extra) {
  $command = "Set-Location -LiteralPath '$($root -replace "'", "''")'; & '$($node -replace "'", "''")' --disable-warning=ExperimentalWarning src\cli.ts run$extra"
  $encoded = [Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes($command))
  New-ScheduledTaskAction -Execute 'powershell.exe' -Argument "-NoProfile -NonInteractive -WindowStyle Hidden -EncodedCommand $encoded" -WorkingDirectory $root
}
# StartWhenAvailable: if the laptop was off at that time, the run starts when it is on again
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -RunOnlyIfNetworkAvailable -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Hours 2) -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 10)
$who = New-ScheduledTaskPrincipal -UserId "$env:USERDOMAIN\$env:USERNAME" -LogonType Interactive -RunLevel Limited

Register-ScheduledTask -Force -TaskName $names.Daily -Action (New-Action '') -Trigger (New-ScheduledTaskTrigger -Daily -At $DailyAt) -Settings $settings -Principal $who -Description 'Writes, checks and schedules posts for the personal X account' | Out-Null
$checks = '10:05', '14:05', '18:05', '22:05' | ForEach-Object { New-ScheduledTaskTrigger -Daily -At $_ }
Register-ScheduledTask -Force -TaskName $names.Light -Action (New-Action ' --light') -Trigger $checks -Settings $settings -Principal $who -Description 'Refills Buffer, reads results and new comments' | Out-Null
Write-Host "Done. Full run every day at $DailyAt, short checks at 10:05, 14:05, 18:05 and 22:05."
Write-Host 'Dashboard: npm run xb -- dashboard'
