import argparse,json,platform,sys,subprocess,shutil
from datetime import datetime,timezone
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--out',required=True);a=p.parse_args()
v=Path('C:/Program Files (x86)/Microsoft Visual Studio/Installer/vswhere.exe')
vs=subprocess.run([str(v),'-latest','-products','*','-property','installationPath'],capture_output=True,text=True).stdout.strip() if v.exists() else None
r=dict(platform=platform.platform(),python=sys.version,python_exe=sys.executable,git=shutil.which('git'),visual_studio=vs,cpu=platform.processor(),leak_sanitizer='NOT_RUN')
def version(cmd):
 try:
  q=subprocess.run(cmd,capture_output=True,text=True,errors='replace',timeout=15);return (q.stdout+q.stderr).strip()
 except Exception as e:return str(e)
r['git_version']=version(['git','--version'])
if vs:
 base=Path(vs)
 r['cmake_version']=version([str(base/'Common7/IDE/CommonExtensions/Microsoft/CMake/CMake/bin/cmake.exe'),'--version'])
 compiler=sorted((base/'VC/Tools/MSVC').glob('*/bin/Hostx64/x64/cl.exe'))[-1]
 r['compiler_version']=version([str(compiler)])
r['hardware']=version(['powershell','-NoProfile','-Command',"Get-CimInstance Win32_ComputerSystem | Select-Object TotalPhysicalMemory,Model | ConvertTo-Json"])
r['captured_utc']=datetime.now(timezone.utc).isoformat()
r['cpu_state']=version(['powershell','-NoProfile','-Command',"Get-CimInstance Win32_Processor | Select-Object Name,NumberOfCores,NumberOfLogicalProcessors,CurrentClockSpeed,MaxClockSpeed,LoadPercentage | ConvertTo-Json"])
r['power_scheme']=version(['powercfg','/getactivescheme'])
r['temperature']='NOT_AVAILABLE: no calibrated CPU temperature sensor queried'
r['disk']=dict(zip(['total','used','free'],shutil.disk_usage(Path.cwd())))
f=Path(a.out);f.parent.mkdir(parents=True,exist_ok=True);f.write_text(json.dumps(r,indent=2));print(json.dumps(r,indent=2))
