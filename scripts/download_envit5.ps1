param(
    [string]$OutputDirectory = (Join-Path $PSScriptRoot '../data/kaggle_models/envit5-translation'),
    [switch]$IncludeWeights
)

$ErrorActionPreference = 'Stop'
$revision = '840bc88104d5a4277af740eaedb024df8c3093e7'
$source = "https://huggingface.co/VietAI/envit5-translation/resolve/$revision"
$weight = 'pytorch_model.bin'
$weightHash = 'eef48b3eee23aae577e965ce8da5b2e9dcadfc4d08a85e2a302ef4b929fb613e'
$files = [ordered]@{
    'config.json' = 721
    'tokenizer.json' = 3488920
    'tokenizer_config.json' = 1189
    'special_tokens_map.json' = 1109
    'spiece.model' = 1102207
    'README.md' = 3679
}
if ($IncludeWeights) {
    $files[$weight] = 1100503117
    Write-Host 'Official PyTorch weights: 1.10 GB. Run this command again to resume a partial download.'
}

$output = [IO.Path]::GetFullPath($OutputDirectory)
New-Item -ItemType Directory -Path $output -Force | Out-Null
$elapsed = [Diagnostics.Stopwatch]::StartNew()

foreach ($file in $files.Keys) {
    $target = Join-Path $output $file
    $partial = "$target.part"
    $size = $files[$file]
    if ((Test-Path -LiteralPath $target -PathType Leaf) -and
        (Get-Item -LiteralPath $target).Length -eq $size -and
        ($file -ne $weight -or (Get-FileHash -LiteralPath $target -Algorithm SHA256).Hash -eq $weightHash)) {
        continue
    }

    $partialSize = 0
    if (Test-Path -LiteralPath $partial -PathType Leaf) {
        $partialSize = (Get-Item -LiteralPath $partial).Length
    }
    if ($partialSize -gt $size) {
        Remove-Item -LiteralPath $partial
        $partialSize = 0
    }
    if ($partialSize -lt $size) {
        $remaining = [int][Math]::Floor(300 - $elapsed.Elapsed.TotalSeconds)
        if ($remaining -lt 1) {
            throw 'Download time limit reached. Run the same command again to resume.'
        }
        $curlArgs = @(
            '--fail', '--location', '--connect-timeout', '15', '--max-time', $remaining,
            '--max-filesize', $size, '--continue-at', '-', '--output', $partial, "$source/$file"
        )
        curl.exe @curlArgs
        if ($LASTEXITCODE -ne 0) {
            throw "Download interrupted for $file. Run the same command again to resume."
        }
    }
    if ((Get-Item -LiteralPath $partial).Length -ne $size) {
        throw "Incomplete file: $partial. Run the same command again to resume."
    }
    if ($file -eq $weight -and (Get-FileHash -LiteralPath $partial -Algorithm SHA256).Hash -ne $weightHash) {
        Remove-Item -LiteralPath $partial
        throw 'Weight checksum did not match. Run the same command again to download a fresh copy.'
    }
    Move-Item -LiteralPath $partial -Destination $target -Force
}

if ($IncludeWeights) {
    Write-Host "Kaggle Model files ready: $output"
} else {
    Write-Host "Tokenizer and config saved to $output"
    Write-Host 'Run again with -IncludeWeights to add the 1.10 GB PyTorch checkpoint.'
}
