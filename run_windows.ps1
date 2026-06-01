$projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $projectRoot

$env:SERVO_MODE = if ($env:SERVO_MODE) { $env:SERVO_MODE } else { "mock" }
conda run -n base python main.py
