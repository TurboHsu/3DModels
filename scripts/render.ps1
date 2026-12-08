<#
.SYNOPSIS
    Render build123d (and legacy OpenSCAD) models into STEP/STL/3MF and PNG previews.
.EXAMPLE
    .\scripts\render.ps1 sony_xm4_desk_hanger
    .\scripts\render.ps1 -All
    .\scripts\render.ps1 sony_xm4_desk_hanger -Formats "step,stl"
    .\scripts\render.ps1 sony_xm4_desk_hanger -ExportOnly
    .\scripts\render.ps1 sony_xm4_desk_hanger -PreviewOnly
#>
[CmdletBinding()]
param(
    [Parameter(Position = 0, ValueFromRemainingArguments = $true)]
    [string[]]$Models,
    [switch]$All,
    [string]$Formats,
    [switch]$ExportOnly,
    [switch]$StlOnly,
    [switch]$PreviewOnly,
    [switch]$NoStrict,
    [string]$OpenScad
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$pyArgs = @("run", "render")
if ($All) { $pyArgs += "--all" }
if ($Formats) { $pyArgs += @("--formats", $Formats) }
if ($ExportOnly -or $StlOnly) { $pyArgs += "--export-only" }
if ($PreviewOnly) { $pyArgs += "--preview-only" }
if ($NoStrict) { $pyArgs += "--no-strict" }
if ($OpenScad) { $pyArgs += @("--openscad", $OpenScad) }
if ($Models) { $pyArgs += $Models }

& uv @pyArgs
exit $LASTEXITCODE
