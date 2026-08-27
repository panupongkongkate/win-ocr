param(
    [string]$Destination = (Join-Path $PSScriptRoot '..\oneocr\runtime')
)

$package = Get-AppxPackage -Name Microsoft.ScreenSketch | Select-Object -First 1
if (-not $package) {
    throw 'Snipping Tool is not installed. Install it from Microsoft Store first.'
}

$source = Join-Path $package.InstallLocation 'SnippingTool'
$required = 'oneocr.dll', 'oneocr.onemodel', 'onnxruntime.dll'
$missing = $required | Where-Object { -not (Test-Path -LiteralPath (Join-Path $source $_)) }
if ($missing) {
    throw "This Snipping Tool version does not expose the required runtime files: $($missing -join ', ')"
}

New-Item -ItemType Directory -Path $Destination -Force | Out-Null
foreach ($file in $required) {
    Copy-Item -LiteralPath (Join-Path $source $file) -Destination (Join-Path $Destination $file) -Force
}

Write-Host "OneOCR runtime installed in $Destination"
