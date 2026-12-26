# Runs Stationwalk every day through the Windows Task Scheduler.
#   powershell -ExecutionPolicy Bypass -File deploy\windows\install-task.ps1
#   powershell -ExecutionPolicy Bypass -File deploy\windows\install-task.ps1 -Remove
param([string]$At = '07:23', [int]$RepeatHours = 3, [switch]$Remove)
$ErrorActionPreference = 'Stop'
$name = 'Stationwalk daily publishing'
if ($Remove) {
  Unregister-ScheduledTask -TaskName $name -Confirm:$false
  Write-Host "Removed: $name"
  exit 0
}
$root = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$node = (Get-Command node.exe).Source
$tsx = Join-Path $root 'node_modules\tsx\dist\cli.mjs'
if (-not (Test-Path $tsx)) { throw 'Run "npm install" in the project folder first.' }
if (-not (Get-Command ffmpeg.exe -ErrorAction SilentlyContinue)) { throw 'ffmpeg was not found. Install it with: winget install Gyan.FFmpeg' }
if (-not (Test-Path (Join-Path $root '.env'))) { Write-Warning 'There is no .env file with BUFFER_API_KEY yet.' }

$action = New-ScheduledTaskAction -Execute $node -Argument "`"$tsx`" pipeline\publish\cli.ts run" -WorkingDirectory $root
# Once a day, then every few hours, so failed uploads are tried again on the same day
$trigger = New-ScheduledTaskTrigger -Daily -At $At
$trigger.Repetition = (New-ScheduledTaskTrigger -Once -At $At -RepetitionInterval (New-TimeSpan -Hours $RepeatHours) -RepetitionDuration (New-TimeSpan -Hours 15)).Repetition
# StartWhenAvailable: a run that was missed while the laptop was off starts as soon as it is on
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -WakeToRun -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Hours 6)
Register-ScheduledTask -TaskName $name -Action $action -Trigger $trigger -Settings $settings -Description 'Fills the Buffer queue for Instagram, TikTok and YouTube.' -Force | Out-Null
Write-Host "Installed: $name, every day at $At and then every $RepeatHours hours."
Write-Host "Start it now:  Start-ScheduledTask -TaskName '$name'"
