[CmdletBinding()]
param(
    [switch]$Execute
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$workspaceRoot = $PSScriptRoot
$cacheRoot = Join-Path $workspaceRoot ".cache"
$tmpRoot = Join-Path $workspaceRoot "tests\tmp"
$allowedRoots = @($cacheRoot, $tmpRoot)

function Get-NormalizedDirPath {
    param([Parameter(Mandatory = $true)][string]$PathValue)
    return ($PathValue.TrimEnd('\') + '\')
}

function Test-IsUnderAllowedRoot {
    param(
        [Parameter(Mandatory = $true)][string]$CandidatePath,
        [Parameter(Mandatory = $true)][string[]]$Roots
    )
    $resolvedCandidate = [System.IO.Path]::GetFullPath($CandidatePath)
    $normCandidate = Get-NormalizedDirPath -PathValue $resolvedCandidate
    foreach ($r in $Roots) {
        $resolvedRoot = [System.IO.Path]::GetFullPath($r)
        $normRoot = Get-NormalizedDirPath -PathValue $resolvedRoot
        if ($normCandidate.StartsWith($normRoot, [System.StringComparison]::OrdinalIgnoreCase)) {
            return $true
        }
    }
    return $false
}

function Test-IsReparsePoint {
    param([Parameter(Mandatory = $true)][System.IO.FileSystemInfo]$Item)
    return (($Item.Attributes -band [System.IO.FileAttributes]::ReparsePoint) -ne 0)
}

$filesToDelete = New-Object System.Collections.Generic.List[System.IO.FileInfo]
$dirsToRemove = New-Object System.Collections.Generic.List[System.IO.DirectoryInfo]

function Walk-SafeDirectory {
    param(
        [Parameter(Mandatory = $true)][System.IO.DirectoryInfo]$DirInfo,
        [Parameter(Mandatory = $true)][bool]$IsRoot
    )
    if (Test-IsReparsePoint -Item $DirInfo) {
        Write-Output ("SKIP_SYMLINK_DIR: {0}" -f $DirInfo.FullName)
        return
    }
    if (-not (Test-IsUnderAllowedRoot -CandidatePath $DirInfo.FullName -Roots $allowedRoots)) {
        Write-Output ("SKIP_OUTSIDE_ALLOWED: {0}" -f $DirInfo.FullName)
        return
    }

    foreach ($subDir in $DirInfo.GetDirectories()) {
        Walk-SafeDirectory -DirInfo $subDir -IsRoot $false
    }

    foreach ($file in $DirInfo.GetFiles()) {
        if (Test-IsReparsePoint -Item $file) {
            Write-Output ("SKIP_SYMLINK_FILE: {0}" -f $file.FullName)
            continue
        }
        $filesToDelete.Add($file)
    }

    if (-not $IsRoot) {
        $dirsToRemove.Add($DirInfo)
    }
}

foreach ($rootPath in $allowedRoots) {
    if (-not (Test-Path -LiteralPath $rootPath)) {
        Write-Output ("MISSING_ROOT (skip): {0}" -f $rootPath)
        continue
    }
    $rootInfo = New-Object System.IO.DirectoryInfo($rootPath)
    Walk-SafeDirectory -DirInfo $rootInfo -IsRoot $true
}

$totalBytes = 0L
$deletedFiles = 0
foreach ($f in $filesToDelete) {
    if (Test-IsReparsePoint -Item $f) {
        Write-Output ("SKIP_SYMLINK_FILE: {0}" -f $f.FullName)
        continue
    }
    $totalBytes += $f.Length
    $deletedFiles++
    if ($Execute) {
        Remove-Item -LiteralPath $f.FullName -Force
        Write-Output ("DELETED_FILE: {0}" -f $f.FullName)
    } else {
        Write-Output ("WOULD_DELETE_FILE: {0}" -f $f.FullName)
    }
}

$removedDirs = 0
foreach ($d in $dirsToRemove) {
    if (Test-IsReparsePoint -Item $d) {
        Write-Output ("SKIP_SYMLINK_DIR: {0}" -f $d.FullName)
        continue
    }
    if (-not (Test-IsUnderAllowedRoot -CandidatePath $d.FullName -Roots $allowedRoots)) {
        continue
    }
    if ($Execute) {
        if ((Test-Path -LiteralPath $d.FullName) -and ($d.GetFileSystemInfos().Count -eq 0)) {
            Remove-Item -LiteralPath $d.FullName -Force
            $removedDirs++
            Write-Output ("REMOVED_EMPTY_DIR: {0}" -f $d.FullName)
        }
    } else {
        $removedDirs++
        Write-Output ("WOULD_REMOVE_DIR: {0}" -f $d.FullName)
    }
}

$totalMB = [math]::Round(($totalBytes / 1MB), 4)
if ($Execute) {
    Write-Output ("SUMMARY [EXECUTE]: deleted_files={0}, removed_empty_dirs={1}, total_MB={2}" -f $deletedFiles, $removedDirs, $totalMB)
} else {
    Write-Output ("SUMMARY [DRY-RUN]: would_delete_files={0}, would_remove_dirs={1}, total_MB={2}" -f $deletedFiles, $removedDirs, $totalMB)
}
