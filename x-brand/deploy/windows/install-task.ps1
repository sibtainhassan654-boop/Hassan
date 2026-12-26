# Starts x-brand automatically on Windows. Run once in PowerShell, inside the x-brand folder:
#   powershell -ExecutionPolicy Bypass -File deploy\windows\install-task.ps1
# Remove it again:  ... install-task.ps1 -Remove
param([switch]$Remove, [string]$DailyAt = '06:10')
$ErrorActionPreference = 'Stop'
$names = @{ Daily = 'x-brand daily'; Light = 'x-brand check'; News = 'x-brand news' }   # own names, the Stationwalk task is not touched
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

$browsers = @("${env:ProgramFiles(x86)}\Microsoft\Edge\Application\msedge.exe", "$env:ProgramFiles\Microsoft\Edge\Application\msedge.exe", "$env:ProgramFiles\Google\Chrome\Application\chrome.exe", "${env:ProgramFiles(x86)}\Google\Chrome\Application\chrome.exe", "$env:LOCALAPPDATA\Google\Chrome\Application\chrome.exe")
if (-not ($browsers | Where-Object { Test-Path $_ })) { Write-Warning 'Neither Edge nor Chrome was found. Graphics need one of them.' }
if (-not (Get-Command claude -ErrorAction SilentlyContinue)) { Write-Warning 'Claude Code was not found. Without it no new posts are written.' }

function New-Action([string]$extra, [string]$verb = 'run') {
  $command = "Set-Location -LiteralPath '$($root -replace "'", "''")'; & '$($node -replace "'", "''")' --disable-warning=ExperimentalWarning src\cli.ts $verb$extra"
  $encoded = [Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes($command))
  New-ScheduledTaskAction -Execute 'powershell.exe' -Argument "-NoProfile -NonInteractive -WindowStyle Hidden -EncodedCommand $encoded" -WorkingDirectory $root
}
# StartWhenAvailable: if the laptop was off at that time, the run starts when it is on again
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -RunOnlyIfNetworkAvailable -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Hours 2) -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 10)
$who = New-ScheduledTaskPrincipal -UserId "$env:USERDOMAIN\$env:USERNAME" -LogonType Interactive -RunLevel Limited

Register-ScheduledTask -Force -TaskName $names.Daily -Action (New-Action '') -Trigger (New-ScheduledTaskTrigger -Daily -At $DailyAt) -Settings $settings -Principal $who -Description 'Writes, checks and schedules posts for the personal X account' | Out-Null
$checks = '14:05', '21:35' | ForEach-Object { New-ScheduledTaskTrigger -Daily -At $_ }
Register-ScheduledTask -Force -TaskName $names.Light -Action (New-Action ' --light') -Trigger $checks -Settings $settings -Principal $who -Description 'Refills Buffer, reads results and new comments' | Out-Null
$news = '09:35', '11:35', '17:05', '19:35' | ForEach-Object { New-ScheduledTaskTrigger -Daily -At $_ }
Register-ScheduledTask -Force -TaskName $names.News -Action (New-Action '' 'news') -Trigger $news -Settings $settings -Principal $who -Description 'Reads news feeds and prepares posts for approval' | Out-Null
Write-Host "Done. News also at 09:35, 11:35, 17:05 and 19:35. Full run every day at $DailyAt, short checks at 14:05 and 21:35."
Write-Host 'Dashboard: npm run xb -- dashboard'
