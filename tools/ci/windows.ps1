# windows.ps1 SOURCES OUT: on Windows with Visual Studio: programs with their PDB, as OUT\NAME.exe and OUT\NAME.pdb, from the sources of tools/oracle/pdb/src and from open ones that
# are fetched and checked by their hash. All with the C library as a DLL, so that no code of it is in them.
param([string]$sources, [string]$out)
$ErrorActionPreference = 'Stop'
New-Item -ItemType Directory -Force $out | Out-Null; $out = (Resolve-Path $out).Path; $sources = (Resolve-Path $sources).Path
$work = Join-Path ([IO.Path]::GetTempPath()) ([IO.Path]::GetRandomFileName()); New-Item -ItemType Directory $work | Out-Null
$vs = & "${env:ProgramFiles(x86)}\Microsoft Visual Studio\Installer\vswhere.exe" -latest -products * -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath
cmd /c "call `"$vs\VC\Auxiliary\Build\vcvars64.bat`" > nul && set" | ForEach-Object { $k, $v = $_ -split '=', 2; if ($k) { Set-Item "env:$k" $v } }
function Fetch($url, $sum, $folder) {
  $f = Join-Path $work ($url -split '/')[-1]
  curl.exe -fsSL --retry 3 $url -o $f; if ($LASTEXITCODE) { throw "cannot fetch $url" }
  if ((Get-FileHash $f -Algorithm SHA256).Hash -ne $sum) { throw "$url is not what it was" }
  & "$env:SystemRoot\System32\tar.exe" -xf $f -C $work; if ($LASTEXITCODE) { throw "cannot unpack $f" }
  Join-Path $work $folder
}
$script:bad = 0
function Make($name, $files, $flags, $link) {
  $d = Join-Path $work "o-$name"; New-Item -ItemType Directory $d | Out-Null; Push-Location $d
  $said = & cl.exe /nologo /MP /EHsc /bigobj /Zi /W0 @flags @files "/Fe$name.exe" "/Fd$name-c.pdb" /link /debug:full "/pdb:$name.pdb" @link 2>&1
  if ($LASTEXITCODE -or -not (Test-Path "$name.pdb")) { "FAILED ${name}:"; $said | Select-Object -Last 12; $script:bad++ }
  else { Copy-Item "$name.exe", "$name.pdb" $out; "${name}: $((Get-Item "$name.exe").Length) and $((Get-Item "$name.pdb").Length) bytes" }
  Pop-Location
}
$kinds = "$sources\kinds.cpp", "$sources\plain.c"; $stl = "$sources\stl.cpp"; $small = '/opt:ref,icf'
Make 'kinds-od' $kinds ('/std:c++20', '/Od', '/MD', '/DWITH_MAIN') @('/incremental:no')
Make 'kinds-o2' $kinds ('/std:c++20', '/O2', '/MD', '/DWITH_MAIN') @($small)
Make 'kinds-ltcg' $kinds ('/std:c++20', '/O2', '/GL', '/Gw', '/MD', '/DWITH_MAIN') @('/ltcg', $small)
Make 'kinds-vmg' $kinds ('/std:c++17', '/O1', '/MD', '/vmg', '/vmv', '/J', '/GR-', '/DWITH_MAIN', '/DNO_BYMEMBER') @('/incremental:no')
Make 'stl-od' @($stl) ('/std:c++20', '/Od', '/MD') @('/incremental:no')
Make 'stl-o2' @($stl) ('/std:c++20', '/O2', '/MD') @($small)
$d = Fetch 'https://www.sqlite.org/2025/sqlite-amalgamation-3490100.zip' '6cebd1d8403fc58c30e93939b246f3e6e58d0765a5cd50546f16c00fd805d2c3' 'sqlite-amalgamation-3490100'
Make 'sqlite' ("$d\sqlite3.c", "$d\shell.c") ('/O2', '/MD') @($small)
$d = Fetch 'https://www.lua.org/ftp/lua-5.4.7.tar.gz' '9fbf5e28ef86c69858f6d3d34eccc32e911c1a28b4120ff3e84aaa70cfbf1e30' 'lua-5.4.7\src'
Make 'lua' (Get-ChildItem "$d\*.c" -Exclude luac.c | ForEach-Object FullName) ('/O2', '/MD') @($small)
Remove-Item -Recurse -Force $work
exit $script:bad
