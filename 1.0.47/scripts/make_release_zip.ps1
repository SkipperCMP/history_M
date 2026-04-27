# ================= CONFIG =================
$ErrorActionPreference = "Stop"

$ProjectRoot = (Get-Location).Path

$VersionFile = Join-Path $ProjectRoot "VERSION"
if (-not (Test-Path $VersionFile)) {
    throw "VERSION file not found in project root"
}

$VersionName = (Get-Content $VersionFile -Raw)
$VersionName = ($VersionName -replace "^\uFEFF", "").Trim()
if ([string]::IsNullOrWhiteSpace($VersionName)) {
    throw "VERSION file is empty"
}

# sanitize filename for Windows (VERSION can contain ":" etc.)
$SafeVersionName = ($VersionName -replace '[<>:"/\\|?*\x00-\x1F]', '_').Trim()
if ([string]::IsNullOrWhiteSpace($SafeVersionName)) {
    throw "VERSION after sanitization is empty"
}

$ZipName = "$SafeVersionName.zip"
$ZipPath = Join-Path $ProjectRoot $ZipName

# ================= EXCLUDES (regex against relative path with backslashes) =================
$ExcludeRegex = @(
    # Python
    '(^|\\)__pycache__(\\|$)',
    '\.pyc$',

    # Virtual env
    '(^|\\)venv(\\|$)',
    '(^|\\)\.venv(\\|$)',
    '(^|\\)\.env(\\|$)',
    '(^|\\)\.env\..*',

    # IDE
    '(^|\\)\.vscode(\\|$)',
    '(^|\\)\.idea(\\|$)',

    # Git
    '(^|\\)\.git(\\|$)',

    # Logs / temp
    '\.log$',
    '(^|\\)logs(\\|$)',
    '(^|\\)tmp(\\|$)',
    '\.tmp$',

    # Runtime data (исключаем всё содержимое runtime целиком,
    # чтобы не возиться с перечнем артефактов)
    '(^|\\)runtime(\\|$)',

    # Backups / archives
    '\.zip$',
    '\.bak$',

    # Exports
    '(^|\\)exports(\\|$)',

    # OS noise
    '(^|\\)Thumbs\.db$',
    '(^|\\)\.DS_Store$'
)

function Should-IncludeFile([string]$RelativePath) {
    foreach ($rx in $ExcludeRegex) {
        if ($RelativePath -match $rx) { return $false }
    }
    return $true
}

# ================= COLLECT FILES =================
$AllFiles = Get-ChildItem -Path $ProjectRoot -Recurse -File -Force

# Delete target zip from disk if exists (and exclude it from candidates)
if (Test-Path $ZipPath) { Remove-Item $ZipPath -Force }

$FilesToAdd = foreach ($f in $AllFiles) {
    # Do not include the zip we are creating
    if ($f.FullName -eq $ZipPath) { continue }

    $rel = $f.FullName.Substring($ProjectRoot.Length).TrimStart('\','/')
    $relWin = $rel -replace '/', '\'

    if (Should-IncludeFile $relWin) {
        [PSCustomObject]@{ Full = $f.FullName; Rel = $relWin }
    }
}

if (-not $FilesToAdd -or $FilesToAdd.Count -eq 0) {
    throw "No files selected for archive (check exclude rules)"
}

# ================= CREATE ZIP (preserve folders) =================
Add-Type -AssemblyName System.IO.Compression
Add-Type -AssemblyName System.IO.Compression.FileSystem

$zip = [System.IO.Compression.ZipFile]::Open($ZipPath, [System.IO.Compression.ZipArchiveMode]::Create)
try {
    foreach ($item in $FilesToAdd) {
        # entry path inside zip uses forward slashes
        $entry = ($item.Rel -replace '\\', '/')
        [System.IO.Compression.ZipFileExtensions]::CreateEntryFromFile(
            $zip, $item.Full, $entry, [System.IO.Compression.CompressionLevel]::Optimal
        ) | Out-Null
    }
}
finally {
    if ($null -ne $zip) { $zip.Dispose() }
}

if (Test-Path $ZipPath) {
    Write-Host "[OK] Archive created:" $ZipPath
    Write-Host ("Files added: {0}" -f $FilesToAdd.Count)
} else {
    throw "Archive NOT created: $ZipPath"
}
