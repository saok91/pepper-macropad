param([string]$KiCadBin = 'C:\Program Files\KiCad\10.0\bin')
$ErrorActionPreference = 'Stop'
Push-Location (Split-Path $PSScriptRoot -Parent)
try {
    $cli = Join-Path $KiCadBin 'kicad-cli.exe'
    $python = Join-Path $KiCadBin 'python.exe'
    function Invoke-Checked([string[]]$Arguments) {
        & $cli @Arguments
        if ($LASTEXITCODE -ne 0) { throw "KiCad failed: $Arguments" }
    }
    New-Item -ItemType Directory -Force review/final | Out-Null
    Invoke-Checked @('sch','erc','--format','json','-o','review/final/erc.json','kicad/pepper/pepper.kicad_sch')
    Invoke-Checked @('pcb','drc','--refill-zones','--schematic-parity','--format','json','-o','review/final/drc.json','kicad/pepper/pepper.kicad_pcb')
    Invoke-Checked @('sch','export','netlist','--format','kicadxml','-o','review/final/netlist.xml','kicad/pepper/pepper.kicad_sch')
    & $python review/verify_design.py
    if ($LASTEXITCODE -ne 0) { throw 'Independent design checks failed' }
    Write-Output 'Passed electrical checks. Read review/README.md for two assembly warnings and release conditions.'
} finally { Pop-Location }
