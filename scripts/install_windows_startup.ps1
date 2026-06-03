$ErrorActionPreference = "Stop"
$ProjectPath = Split-Path -Parent $PSScriptRoot
$Python = Join-Path $ProjectPath ".venv\Scripts\python.exe"
if (!(Test-Path $Python)) {
    $Python = "python"
}
$Action = New-ScheduledTaskAction -Execute $Python -Argument "run.py --daemon" -WorkingDirectory $ProjectPath
$TriggerAtLogon = New-ScheduledTaskTrigger -AtLogOn
$TriggerDaily = New-ScheduledTaskTrigger -Daily -At 7:00AM
$Settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable
Register-ScheduledTask -TaskName "DailyAIResearchAgent" -Action $Action -Trigger @($TriggerAtLogon, $TriggerDaily) -Settings $Settings -Description "Local Ollama daily AI research brief" -Force
Write-Host "Installed Windows Scheduled Task: DailyAIResearchAgent"
