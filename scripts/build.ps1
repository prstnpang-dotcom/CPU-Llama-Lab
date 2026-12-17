param([ValidateSet("release","asan","research","research-asan","variants","variants-asan","kernel-v2","kernel-v2-asan")][string]$Preset="release")
$ErrorActionPreference="Stop"
$vswhere="${env:ProgramFiles(x86)}\Microsoft Visual Studio\Installer\vswhere.exe"
$vs=& $vswhere -latest -products * -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath
if(!$vs){throw "MSVC C++ workload missing"}
$env:PATH="$vs\Common7\IDE\CommonExtensions\Microsoft\CMake\CMake\bin;$env:PATH"
if($Preset -like "*asan") {
 $tool=Get-ChildItem "$vs\VC\Tools\MSVC" -Directory | Sort-Object Name -Descending | Select-Object -First 1
 $env:PATH="$($tool.FullName)\bin\Hostx64\x64;$env:PATH"
}
python -X utf8 scripts/build_identity.py begin --preset $Preset
if($LASTEXITCODE){exit $LASTEXITCODE}
cmake --preset $Preset
if($LASTEXITCODE){exit $LASTEXITCODE}
cmake --build --preset $Preset
if($LASTEXITCODE){exit $LASTEXITCODE}
ctest --preset $Preset --output-on-failure
if($LASTEXITCODE){exit $LASTEXITCODE}
python -X utf8 scripts/build_identity.py finish --preset $Preset
exit $LASTEXITCODE
