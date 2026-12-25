# window.ps1 PROGRAM OUT: the real window on Windows against server.py, as window.sh does it on Linux. On a machine that is thrown away: a certificate made here is trusted afterwards.
# Pictures go into the folder OUT, all else into OUT.work.
param([string]$Program, [string]$Out)
$ErrorActionPreference = 'Stop'
New-Item -ItemType Directory -Force $Out, "$Out.work" | Out-Null; $Work = (Resolve-Path "$Out.work").Path; $Out = (Resolve-Path $Out).Path; $Program = (Resolve-Path $Program).Path
Add-Type -AssemblyName System.Windows.Forms, System.Drawing
Add-Type 'using System; using System.Runtime.InteropServices; public class W { [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h); [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow(); [DllImport("user32.dll")] public static extern bool SetProcessDPIAware(); }'
[W]::SetProcessDPIAware() | Out-Null
$v = '2.11.9'; $zip = "$Work\caddy.zip"
Invoke-WebRequest "https://github.com/caddyserver/caddy/releases/download/v$v/caddy_${v}_windows_amd64.zip" -OutFile $zip
if ((Get-FileHash $zip).Hash -ne 'ad93112d335ee687100c4c9f11bced16ca590377976b7fe7883882b9e797e472') { throw 'caddy is not the right one' }
Expand-Archive $zip "$Work\caddy"
$env:XDG_DATA_HOME = "$Work\data"
$server = Start-Process python -ArgumentList "`"$PSScriptRoot\server.py`"", 7777, "`"$Work\written`"" -PassThru -WindowStyle Hidden
$caddy = Start-Process "$Work\caddy\caddy.exe" -ArgumentList 'run', '--config', "`"$PSScriptRoot\Caddyfile`"", '--adapter', 'caddyfile' -PassThru -WindowStyle Hidden
function Pic($name) {
  $b = [System.Windows.Forms.SystemInformation]::VirtualScreen; $i = New-Object System.Drawing.Bitmap $b.Width, $b.Height
  [System.Drawing.Graphics]::FromImage($i).CopyFromScreen($b.Location, [System.Drawing.Point]::Empty, $b.Size); $i.Save("$Out\$name.png")
}
function Keys($k, $ms = 500) {
  if ([W]::GetForegroundWindow() -ne $desk.MainWindowHandle) { [W]::SetForegroundWindow($desk.MainWindowHandle) | Out-Null; Start-Sleep -Milliseconds 200 }
  [System.Windows.Forms.SendKeys]::SendWait($k); Start-Sleep -Milliseconds $ms
}
try {
  $root = "$Work\data\caddy\pki\authorities\local\root.crt"
  foreach ($n in 1..100) { if (Test-Path $root) { break }; Start-Sleep -Milliseconds 200 }
  Import-Certificate $root -CertStoreLocation Cert:\LocalMachine\Root | Out-Null
  foreach ($n in 1..50) { try { Invoke-WebRequest https://localhost:8446/health -UseBasicParsing | Out-Null; break } catch { Start-Sleep -Milliseconds 200 } }
  $desk = Start-Process $Program -ArgumentList '--cache', "`"$Work\cache`"" -PassThru
  foreach ($n in 1..100) { $desk.Refresh(); if ($desk.HasExited) { throw "the program has ended with $($desk.ExitCode)" }; if ($desk.MainWindowHandle -ne 0) { break }; Start-Sleep -Milliseconds 200 }
  Start-Sleep 4; Pic 'start'
  Keys 'localhost:8446'; Keys '{ENTER}' 4000; Pic 'connected'
  Keys '^p'; Keys '140001100'; Keys '{ENTER}' 1500
  Keys 'n'; Keys '^a'; Keys 'Oven::double'; Keys '{ENTER}' 2000; Pic 'conflict'
  Keys '{ESC}'; Keys 'n'; Keys '^a'; Keys 'Oven::twice'; Keys '{ENTER}' 2000; Pic 'named'
  Keys 'b' 1500; Pic 'both'; Keys 'h' 1500; Pic 'history'; Keys '{ESC}'; Keys 'b'
  # Brackets mean something to SendKeys.
  Keys '^p'; Keys '>search the c'; Keys '{ENTER}'; Keys '^a'; Keys 'FUN_140001000{(}3' 1500; Pic 'all-c'; Keys '{DOWN}'; Keys '{ENTER}' 1500; Pic 'found'
  Keys 'n'; Keys 'Oven::loop'; Keys '{ENTER}' 1500; Pic 'named-found'
  Keys '^p'; Keys '140001000'; Keys '{ENTER}' 1500; Keys 'd' 1000; Pic 'versions'; Keys '{ENTER}' 1200; Keys 'n'; Pic 'compare'; Keys '{ESC}'
  $desk.Refresh(); if ($desk.HasExited) { throw "the program has ended with $($desk.ExitCode)" }
  if (-not (Test-Path "$Work\written")) { throw 'nothing has arrived at the server' }
  python "$PSScriptRoot\written.py" "$Work\written"; if ($LASTEXITCODE) { throw 'see above' }
  if (-not $desk.CloseMainWindow() -or -not $desk.WaitForExit(10000)) { throw 'the window does not close' }
  # The same program with the address in it asks nobody.
  Copy-Item $Program "$Work\own.exe"; python "$PSScriptRoot\..\address.py" "$Work\own.exe" localhost:8446; if ($LASTEXITCODE) { throw 'see above' }
  Remove-Item "$Work\written.starts"; $desk = Start-Process "$Work\own.exe" -ArgumentList '--cache', "`"$Work\cache2`"" -PassThru; Start-Sleep 6; Pic 'own-address'
  if (-not (Test-Path "$Work\written.starts")) { throw 'the program with an address in it did not go there' }
  'ok: with an address in it, it goes there by itself'
} catch { Pic 'failed'; throw } finally {
  foreach ($p in $desk, $caddy, $server) { if ($p -and -not $p.HasExited) { Stop-Process -Id $p.Id -Force } }
}
