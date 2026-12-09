# schedule_morning.ps1 - step 1.6: ask Windows to run the Radar every weekday morning.
#
# Run it once:      .\schedule_morning.ps1
# To remove it:     Unregister-ScheduledTask -TaskName "AI Radar morning" -Confirm:$false
#
# What it creates: a task in Windows Task Scheduler, only for your user account.
# It needs no admin rights and stores no password: it runs only while you are logged in.

$ErrorActionPreference = "Stop"   # if any command fails, stop here (never print "Done" after an error)

$project = "D:\Personal\ai-radar"
$time = "08:30"   # change this if you want another time

# WHAT to run: the project's Python, without a window (pythonw), on morning.py
$action = New-ScheduledTaskAction `
    -Execute "$project\.venv\Scripts\pythonw.exe" `
    -Argument "morning.py" `
    -WorkingDirectory $project

# WHEN: Monday to Friday at $time
$trigger = New-ScheduledTaskTrigger -Weekly -DaysOfWeek Monday, Tuesday, Wednesday, Thursday, Friday -At $time

# HOW:
#  StartWhenAvailable = if the PC was off or asleep at 08:30, run as soon as it's back
#  battery options    = also run on a laptop that isn't plugged in
#  ExecutionTimeLimit = stop it if something hangs for more than 1 hour
$settings = New-ScheduledTaskSettingsSet `
    -StartWhenAvailable `
    -AllowStartIfOnBatteries `
    -DontStopIfGoingOnBatteries `
    -ExecutionTimeLimit (New-TimeSpan -Hours 1)

# WHO: you, only while you are logged in (no password saved anywhere).
# On a company PC the account has a domain in front, like DOMAIN\name,
# so we ask Windows for the full name instead of using just the user name.
$me = [System.Security.Principal.WindowsIdentity]::GetCurrent().Name
$principal = New-ScheduledTaskPrincipal -UserId $me -LogonType Interactive

Register-ScheduledTask `
    -TaskName "AI Radar morning" `
    -Description "Collects, summarises and ranks AI news for AI Radar (D:\Personal\ai-radar)" `
    -Action $action -Trigger $trigger -Settings $settings -Principal $principal `
    -Force | Out-Null

Write-Host "Done: AI Radar will run Monday to Friday at $time."
Write-Host "Check it in: Start menu > Task Scheduler > Task Scheduler Library > AI Radar morning"
