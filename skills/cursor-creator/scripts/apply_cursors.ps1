<#
.SYNOPSIS
    Shows the current Windows pointer scheme, applies a cursor set of the series, or restores the
    scheme that was there before.

.DESCRIPTION
    status   The scheme name, its 17 role files and the pointer size. Changes nothing.
    plan     What apply would write, next to the current values. Changes nothing.
    apply    The first time (or after a restore), records the current values (17 roles, scheme
             name, Scheme Source) in _source\cursor_assignments.json. Then registers the set under
             the name cursors.py gave it (read from its install.inf, e.g. "Fluent Modern Light") in
             HKCU\Control Panel\Cursors\Schemes, points the 17 roles at <style>\cursors\<form>[-<variant>]\*,
             and reloads the cursors (SystemParametersInfo SPI_SETCURSORS). Mouse Properties then
             shows the scheme by that name.
    restore  Writes the recorded values back, removes the schemes it added, reloads the cursors.
    Everything is under HKCU (no administrator rights); the files stay in the icons folder, so do
    not move them while the scheme is applied.

.EXAMPLE
    .\apply_cursors.ps1 plan -Style fluent -Form modern -Variant sky
    .\apply_cursors.ps1 apply -Style obsidian -Form modern
    .\apply_cursors.ps1 restore
#>
param(
    [Parameter(Position = 0)] [ValidateSet('status', 'plan', 'apply', 'restore')] [string]$Action = 'status',
    [string]$Style,
    [ValidateSet('classic', 'rounded', 'modern')] [string]$Form = 'classic',
    [string]$Variant,    # a color variant built apart (folder <form>-<variant>); none: the main accent
    [string]$Root    # the icons folder; without it, see Resolve-IconsRoot
)
$ErrorActionPreference = 'Stop'

function Resolve-IconsRoot {
    # the icons folder (it holds _source/series.json): -Root, ICON_CREATOR_ROOT, the current folder,
    # <current folder>/Icons, <Pictures>/Icons
    foreach ($given in @(@{ value = $Root; from = '-Root' }, @{ value = $env:ICON_CREATOR_ROOT; from = 'ICON_CREATOR_ROOT' })) {
        if (-not $given.value) { continue }
        $p = [Environment]::ExpandEnvironmentVariables($given.value)
        if (-not (Test-Path -LiteralPath $p -PathType Container)) { throw "Icons folder not found: $p (given by $($given.from))." }
        return (Resolve-Path -LiteralPath $p).ProviderPath
    }
    $here = $PWD.ProviderPath
    foreach ($c in @($here, (Join-Path $here 'Icons'))) {
        if (Test-Path -LiteralPath (Join-Path $c '_source/series.json') -PathType Leaf) { return (Resolve-Path -LiteralPath $c).ProviderPath }
    }
    $pictures = [Environment]::GetFolderPath('MyPictures')
    if (-not $pictures) { $pictures = Join-Path $env:USERPROFILE 'Pictures' }
    $global = Join-Path $pictures 'Icons'
    if (Test-Path -LiteralPath $global -PathType Container) { return (Resolve-Path -LiteralPath $global).ProviderPath }
    throw "Icons folder not found: give -Root <folder>, set `$env:ICON_CREATOR_ROOT, or run the script from the icons folder (the one holding _source/series.json)."
}
$Root = Resolve-IconsRoot

# Registry value names, in the order of a scheme string.
$Roles = 'Arrow', 'Help', 'AppStarting', 'Wait', 'Crosshair', 'IBeam', 'NWPen', 'No', 'SizeNS', 'SizeWE',
         'SizeNWSE', 'SizeNESW', 'SizeAll', 'UpArrow', 'Hand', 'Pin', 'Person'
$Animated = 'AppStarting', 'Wait'
$Key = 'HKCU:\Control Panel\Cursors'
$SchemesKey = 'HKCU:\Control Panel\Cursors\Schemes'
$Record = Join-Path $Root '_source\cursor_assignments.json'

Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
public static class PointerScheme {
    [DllImport("user32.dll", SetLastError = true)]
    static extern bool SystemParametersInfo(uint action, uint param, IntPtr vparam, uint flags);
    // SPI_SETCURSORS reloads the system cursors from the registry; SPIF_UPDATEINIFILE | SPIF_SENDCHANGE.
    public static bool Reload() { return SystemParametersInfo(0x0057, 0, IntPtr.Zero, 0x03); }
}
'@

$SetFolder = if ($Variant) { "$Form-$Variant" } else { $Form }

function Get-RoleFile([string]$style, [string]$role) {
    $ext = if ($Animated -contains $role) { '.ani' } else { '.cur' }
    Join-Path $Root "$style\cursors\$SetFolder\$($role.ToLower())$ext"
}

function Get-SchemeName {
    # the name cursors.py gave the set ("Fluent Modern Light"), as written in its install.inf
    $inf = Join-Path $Root "$Style\cursors\$SetFolder\install.inf"
    $line = Get-Content -LiteralPath $inf -Encoding Ascii | Where-Object { $_ -match '^SCHEME_NAME\s*=\s*"(.+)"' } | Select-Object -First 1
    if (-not $line) { throw "No SCHEME_NAME in $inf (run cursors.py inf)." }
    [void]($line -match '"(.+)"')
    $Matches[1]
}

function Get-Current {
    $item = Get-Item $Key
    $values = [ordered]@{}   # not $roles: PowerShell names ignore case, it would hide $Roles
    foreach ($r in $Roles) { $values[$r] = [string]$item.GetValue($r, '', 'DoNotExpandEnvironmentNames') }
    [ordered]@{
        scheme       = [string]$item.GetValue('', '')
        schemeSource = $item.GetValue('Scheme Source', $null)
        roles        = $values
    }
}

function Get-StyleFiles {
    if (-not $Style) { throw "Give the style: -Style obsidian [-Form modern] [-Variant sky] (a set built by cursors.py)." }
    $files = foreach ($r in $Roles) { Get-RoleFile $Style $r }
    $missing = @($files | Where-Object { -not (Test-Path -LiteralPath $_) })
    if ($missing.Count) { throw "Missing (run cursors.py build first): $($missing -join ', ')" }
    , $files
}

function Save-Record($rec) {
    $json = $rec | ConvertTo-Json -Depth 6
    [IO.File]::WriteAllText($Record, $json, [Text.UTF8Encoding]::new($false))
}

function Set-Role([string]$name, [string]$value) {
    New-ItemProperty -Path $Key -Name $name -Value $value -PropertyType ExpandString -Force | Out-Null
}

$schemeName = if ($Style) { Get-SchemeName } else { '' }

switch ($Action) {
    'status' {
        $cur = Get-Current
        "Scheme: '$($cur.scheme)' (Scheme Source = $($cur.schemeSource))"
        "Pointer size (CursorBaseSize): $((Get-Item $Key).GetValue('CursorBaseSize', 32)) px"
        foreach ($r in $Roles) { '{0,-12} {1}' -f $r, $cur.roles[$r] }
        if (Test-Path -LiteralPath $Record) {
            $rec = Get-Content -LiteralPath $Record -Raw -Encoding UTF8 | ConvertFrom-Json
            if (-not $rec.restored) { "Applied by this skill; 'restore' brings back '$($rec.saved.scheme)'." }
        }
    }
    'plan' {
        $files = Get-StyleFiles
        $cur = Get-Current
        "Would register the scheme '$schemeName' and set (now -> then):"
        for ($i = 0; $i -lt $Roles.Count; $i++) {
            '{0,-12} {1}' -f $Roles[$i], $cur.roles[$Roles[$i]]
            '{0,-12} -> {1}' -f '', $files[$i]
        }
    }
    'apply' {
        $files = Get-StyleFiles
        $rec = $null
        if (Test-Path -LiteralPath $Record) { $rec = Get-Content -LiteralPath $Record -Raw -Encoding UTF8 | ConvertFrom-Json }
        if (-not $rec -or $rec.restored) {
            $rec = [pscustomobject]@{ saved = (Get-Current); savedAt = (Get-Date).ToString('s'); added = @(); applied = @(); restored = $null }
        }
        if (-not (Test-Path $SchemesKey)) { New-Item -Path $SchemesKey | Out-Null }
        New-ItemProperty -Path $SchemesKey -Name $schemeName -Value ($files -join ',') -PropertyType ExpandString -Force | Out-Null
        if (@($rec.added) -notcontains $schemeName) { $rec.added = @($rec.added) + $schemeName }
        for ($i = 0; $i -lt $Roles.Count; $i++) { Set-Role $Roles[$i] $files[$i] }
        Set-ItemProperty -Path $Key -Name '(default)' -Value $schemeName
        New-ItemProperty -Path $Key -Name 'Scheme Source' -Value 1 -PropertyType DWord -Force | Out-Null
        $rec.applied = @($rec.applied) + [pscustomobject]@{ style = $Style; form = $Form; scheme = $schemeName; at = (Get-Date).ToString('s') }
        Save-Record $rec
        if (-not [PointerScheme]::Reload()) { throw "SystemParametersInfo(SPI_SETCURSORS) failed." }
        "Applied '$schemeName'. Restore the previous scheme ('$($rec.saved.scheme)') with: apply_cursors.ps1 restore"
    }
    'restore' {
        if (-not (Test-Path -LiteralPath $Record)) { "Nothing to restore: no cursor set was applied by this skill."; return }
        $rec = Get-Content -LiteralPath $Record -Raw -Encoding UTF8 | ConvertFrom-Json
        if ($rec.restored) { "Already restored on $($rec.restored)."; return }
        foreach ($r in $Roles) { Set-Role $r ([string]$rec.saved.roles.$r) }
        Set-ItemProperty -Path $Key -Name '(default)' -Value ([string]$rec.saved.scheme)
        if ($null -ne $rec.saved.schemeSource) {
            New-ItemProperty -Path $Key -Name 'Scheme Source' -Value ([int]$rec.saved.schemeSource) -PropertyType DWord -Force | Out-Null
        } else {
            Remove-ItemProperty -Path $Key -Name 'Scheme Source' -ErrorAction SilentlyContinue
        }
        foreach ($name in @($rec.added)) { Remove-ItemProperty -Path $SchemesKey -Name $name -ErrorAction SilentlyContinue }
        $rec.restored = (Get-Date).ToString('s')
        Save-Record $rec
        if (-not [PointerScheme]::Reload()) { throw "SystemParametersInfo(SPI_SETCURSORS) failed." }
        "Restored '$($rec.saved.scheme)'."
    }
}
