param(
    [string]$OutputDirectory = (Join-Path $PSScriptRoot '../data/kaggle_runtime')
)

$ErrorActionPreference = 'Stop'
$output = [IO.Path]::GetFullPath($OutputDirectory)
$name = 'lqm-vllm-0.26.0-cp313-cu130'
$bundle = Join-Path $output "$name.bundle"
if (Test-Path -LiteralPath $bundle) {
    Write-Host "Goi da co: $bundle"
    return
}

$build = Join-Path $output ('build-' + [Guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $build -Force | Out-Null
$project = Join-Path $build 'pyproject.toml'
$lock = Join-Path $build 'runtime.lock'
$overlay = Join-Path $build 'overlay.lock'
$site = Join-Path $build 'site'

@'
[project]
name = "lqm-vi-kaggle-runtime"
version = "0.1.0"
requires-python = ">=3.13,<3.14"
dependencies = [
    "vllm==0.26.0",
    "torch==2.11.0+cu130",
    "transformers==5.13.0",
    "openai-harmony==0.0.8",
]
'@ | Set-Content -LiteralPath $project -Encoding ascii

$target = @('--python-version', '3.13.16', '--python-platform', 'x86_64-manylinux_2_35',
            '--torch-backend', 'cu130', '--only-binary', ':all:')
Write-Host 'Resolving and downloading the Linux runtime locally.'
uv pip compile $project @target --no-header --no-annotate --output-file $lock --quiet
if ($LASTEXITCODE -ne 0) { throw 'uv could not resolve the Kaggle runtime.' }

# Reuse the Torch, Triton and CUDA libraries already present in the Kaggle image.
$reuse = @(
    'torch', 'triton', 'cuda-toolkit', 'nvidia-nvjitlink', 'nvidia-nvvm', 'nvidia-nvtx',
    'nvidia-cublas', 'nvidia-cudnn-cu13', 'nvidia-cufft', 'nvidia-cufile', 'nvidia-curand',
    'nvidia-cusolver', 'nvidia-cusparse', 'nvidia-cusparselt-cu13', 'nvidia-nccl-cu13',
    'nvidia-nvshmem-cu13', 'nvidia-cutlass-dsl-libs-cu12'
)
$pins = Get-Content -LiteralPath $lock | Where-Object {
    $package = ($_ -split '==', 2)[0]
    $_ -and -not $_.StartsWith('#') -and $package -notin $reuse -and $package -notlike 'nvidia-cuda-*'
}
$pins | Set-Content -LiteralPath $overlay -Encoding ascii
uv pip install --target $site @target --no-deps --link-mode copy -r $overlay
if ($LASTEXITCODE -ne 0) { throw 'uv could not stage the Linux wheels.' }

$pins | Set-Content -LiteralPath (Join-Path $site '_lqm_runtime.lock') -Encoding ascii
$temporary = Join-Path $build "$name.building"
Write-Host 'Packing Kaggle Input.'
tar.exe -czf $temporary --exclude '*.pyc' --exclude '__pycache__' --exclude '*.exe' --exclude '*.bat' --exclude '*.pyd' --exclude '*.dll' -C $build site
if ($LASTEXITCODE -ne 0) { throw 'Could not pack the offline runtime.' }
Move-Item -LiteralPath $temporary -Destination $bundle
$sha = (Get-FileHash -LiteralPath $bundle -Algorithm SHA256).Hash.ToLowerInvariant()
"$sha  $name.bundle" | Set-Content -LiteralPath (Join-Path $output "$name.sha256") -Encoding ascii
Write-Host "Upload this file as a Kaggle Input: $bundle"
