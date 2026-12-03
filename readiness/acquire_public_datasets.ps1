[CmdletBinding()]
param(
    [switch]$IncludePublicRepositories
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$repoRoot = Split-Path -Parent $PSScriptRoot
$downloadRoot = Join-Path $repoRoot "datasets"
$evidenceRoot = Join-Path $PSScriptRoot "datasets"
New-Item -ItemType Directory -Force -Path $downloadRoot | Out-Null
New-Item -ItemType Directory -Force -Path $evidenceRoot | Out-Null

$results = [System.Collections.Generic.List[object]]::new()

function Add-Result {
    param([hashtable]$Value)
    $results.Add([pscustomobject]$Value)
}

function Download-JsonFeed {
    param(
        [string]$Id,
        [string]$Uri,
        [string]$RelativePath
    )
    $destination = Join-Path $downloadRoot $RelativePath
    $parent = Split-Path -Parent $destination
    New-Item -ItemType Directory -Force -Path $parent | Out-Null
    $started = Get-Date
    try {
        Invoke-WebRequest -Uri $Uri -Headers @{ "User-Agent" = "Cybersecurity-AI-Portfolio/1.0" } -OutFile $destination
        $hash = (Get-FileHash -Algorithm SHA256 -LiteralPath $destination).Hash
        $parsed = Get-Content -Raw -LiteralPath $destination | ConvertFrom-Json
        $count = if ($null -ne $parsed.vulnerabilities) { @($parsed.vulnerabilities).Count } else { $null }
        Add-Result @{
            id = $Id
            source_url = $Uri
            status = "acquired"
            acquired_at = $started.ToString("o")
            path = $destination.Substring($repoRoot.Length + 1)
            sha256 = $hash
            bytes = (Get-Item -LiteralPath $destination).Length
            record_count = $count
            limitations = @("Public feed snapshot; not customer data and not a production vulnerability SLA.")
        }
    } catch {
        Add-Result @{
            id = $Id
            source_url = $Uri
            status = "failed"
            acquired_at = $started.ToString("o")
            error = $_.Exception.Message
        }
    }
}

function Clone-PublicRepository {
    param(
        [string]$Id,
        [string]$Uri,
        [string]$DirectoryName
    )
    $destination = Join-Path $downloadRoot $DirectoryName
    $started = Get-Date
    try {
        if (-not (Test-Path (Join-Path $destination ".git"))) {
            git clone --depth 1 --no-tags $Uri $destination
        }
        $commit = (git -C $destination rev-parse HEAD).Trim()
        $files = @(Get-ChildItem -Recurse -File -LiteralPath $destination | Where-Object { $_.FullName -notmatch "[\\/]\.git[\\/]" })
        $license = @($files | Where-Object { $_.Name -match "^(?i:license|copying|notice)(\..*)?$" } | Select-Object -First 1).Name
        Add-Result @{
            id = $Id
            source_url = $Uri
            status = "acquired"
            acquired_at = $started.ToString("o")
            path = $destination.Substring($repoRoot.Length + 1)
            commit = $commit
            file_count = $files.Count
            bytes = ($files | Measure-Object -Property Length -Sum).Sum
            license_file = $license
            limitations = @("Public research repository snapshot; inspect license and data provenance before use.")
        }
    } catch {
        Add-Result @{
            id = $Id
            source_url = $Uri
            status = "failed"
            acquired_at = $started.ToString("o")
            error = $_.Exception.Message
        }
    }
}

Download-JsonFeed -Id "cisa-kev" -Uri "https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json" -RelativePath "cisa_kev.json"

if ($IncludePublicRepositories) {
    Clone-PublicRepository -Id "vcdb" -Uri "https://github.com/vz-risk/VCDB.git" -DirectoryName "VCDB"
    Clone-PublicRepository -Id "bipia" -Uri "https://github.com/microsoft/BIPIA.git" -DirectoryName "BIPIA"
    Clone-PublicRepository -Id "tensor-trust" -Uri "https://github.com/HumanCompatibleAI/tensor-trust.git" -DirectoryName "tensor-trust"
}

$hashRows = @(Get-ChildItem -Recurse -File -LiteralPath $downloadRoot | Where-Object { $_.FullName -notmatch "[\\/]\.git[\\/]" -and $_.Name -ne "dataset_hashes.csv" } | ForEach-Object {
    $hash = Get-FileHash -Algorithm SHA256 -LiteralPath $_.FullName
    [pscustomobject]@{
        path = $_.FullName.Substring($repoRoot.Length + 1)
        sha256 = $hash.Hash
        bytes = $_.Length
    }
})
$hashRows | Export-Csv -NoTypeInformation -Encoding UTF8 -LiteralPath (Join-Path $downloadRoot "dataset_hashes.csv")

$output = [ordered]@{
    generated_at = (Get-Date).ToString("o")
    environment = [ordered]@{
        powershell = $PSVersionTable.PSVersion.ToString()
        git = (git --version).Trim()
        python = (& python --version 2>&1).ToString().Trim()
    }
    download_root = "datasets/"
    hash_manifest = "datasets/dataset_hashes.csv"
    items = @($results)
    deferred = @(
        "lanl-arcs: source access terms/registration and retention approval required",
        "cic-ids2017: source terms/citation/retention decision required",
        "agentdojo: isolated dependency and license review required"
    )
}
$json = $output | ConvertTo-Json -Depth 8
[System.IO.File]::WriteAllText(
    (Join-Path $evidenceRoot "acquisition-results.json"),
    $json,
    (New-Object System.Text.UTF8Encoding($false))
)
$json
