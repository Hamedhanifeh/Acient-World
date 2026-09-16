param(
    [string]$UserModDirectory = ""
)

$ErrorActionPreference = "Stop"
$RepositoryRoot = Split-Path -Parent $PSScriptRoot
$Source = Join-Path $RepositoryRoot "mod\Ancient_World_Lite"
$Descriptor = Join-Path $RepositoryRoot "mod\Ancient_World_Lite.mod"

if (-not $UserModDirectory) {
    $Candidates = @()
    if ($env:OneDrive) {
        $Candidates += Join-Path $env:OneDrive "Documents\Paradox Interactive\Hearts of Iron IV\mod"
    }
    if ($env:USERPROFILE) {
        $Candidates += Join-Path $env:USERPROFILE "Documents\Paradox Interactive\Hearts of Iron IV\mod"
    }
    $UserModDirectory = $Candidates | Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
}

if (-not $UserModDirectory) {
    throw "HOI4 user mod directory was not found. Pass -UserModDirectory explicitly."
}

$ModRoot = [IO.Path]::GetFullPath($UserModDirectory)
$Target = [IO.Path]::GetFullPath((Join-Path $ModRoot "Ancient_World_Lite"))
if (-not $Target.StartsWith($ModRoot, [StringComparison]::OrdinalIgnoreCase)) {
    throw "Unsafe target path."
}
if ((Split-Path -Leaf $Target) -ne "Ancient_World_Lite") {
    throw "Unexpected mod target name."
}

if (Test-Path -LiteralPath $Target) {
    Remove-Item -LiteralPath $Target -Recurse -Force
}
New-Item -ItemType Directory -Force -Path $Target | Out-Null
Copy-Item -Path (Join-Path $Source "*") -Destination $Target -Recurse -Force
Copy-Item -LiteralPath $Descriptor -Destination (Join-Path $ModRoot "Ancient_World_Lite.mod") -Force

$Problems = @()
Get-ChildItem -LiteralPath $Source -Recurse -File | ForEach-Object {
    $Relative = $_.FullName.Substring($Source.Length).TrimStart("\")
    $Installed = Join-Path $Target $Relative
    if (-not (Test-Path -LiteralPath $Installed)) {
        $Problems += "missing:$Relative"
    }
    elseif ((Get-FileHash -LiteralPath $_.FullName).Hash -ne (Get-FileHash -LiteralPath $Installed).Hash) {
        $Problems += "hash:$Relative"
    }
}

if ($Problems.Count -gt 0) {
    throw "Installation verification failed: $($Problems -join ', ')"
}

Write-Output "ANCIENT_WORLD_LITE_INSTALL=PASS"
Write-Output "TARGET=$Target"
