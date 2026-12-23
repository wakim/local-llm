#Requires -Version 7.0
<#
.SYNOPSIS
  Rediscover the Mac on the LAN and point an SSH alias at it.

.DESCRIPTION
  The Mac's LAN address is DHCP-assigned and can change. This script:
    1. tries the alias as configured (keeps working when HostName is the
       Bonjour name, e.g. My-Mac.local);
    2. otherwise scans the subnet for hosts with port 22 open;
    3. checks each candidate with the User and IdentityFile already set in the
       alias block of ~/.ssh/config, looking for a macOS answer;
    4. rewrites HostName in that block and keeps a config.bak backup.

  It stores nothing of its own (no addresses, users or keys), so it works for
  any user who already has a working alias.

.PARAMETER Alias
  SSH alias to check and update. Default: macbook.

.PARAMETER Subnet
  Subnet prefix to scan, e.g. 192.168.0 (the whole /24 is scanned). Default:
  the first three octets of the alias HostName when it is an IPv4 address,
  otherwise the subnet of the local default route.

.PARAMETER TimeoutMs
  TCP connect timeout per host during the scan. Default: 800.

.PARAMETER SkipMdns
  Do not try the alias as configured first; scan right away.

.EXAMPLE
  ./scripts/find-mac.ps1

.EXAMPLE
  ./scripts/find-mac.ps1 -Alias macbook -Subnet 192.168.1 -SkipMdns
#>
[CmdletBinding()]
param(
    [string]$Alias = 'macbook',
    [string]$Subnet,
    [int]$TimeoutMs = 800,
    [switch]$SkipMdns
)

$ErrorActionPreference = 'Stop'
$configPath = Join-Path $HOME '.ssh/config'
if (-not (Test-Path $configPath)) { throw "SSH config not found: $configPath" }

# --- read the alias block --------------------------------------------------
$raw = [IO.File]::ReadAllText($configPath)
$nl = if ($raw -match "`r`n") { "`r`n" } else { "`n" }
$lines = @($raw -split "`r?`n")

$start = -1
for ($i = 0; $i -lt $lines.Count; $i++) {
    if ($lines[$i] -match '^\s*Host\s+(.+)$' -and (($Matches[1] -split '\s+') -contains $Alias)) {
        $start = $i
        break
    }
}
if ($start -lt 0) { throw "Alias '$Alias' not found in $configPath" }
$end = $lines.Count
for ($i = $start + 1; $i -lt $lines.Count; $i++) {
    if ($lines[$i] -match '^\s*Host\s') { $end = $i; break }
}

function Get-BlockValue([string]$Key) {
    for ($i = $start + 1; $i -lt $end; $i++) {
        if ($lines[$i] -match "^\s*$Key\s+(.+?)\s*$") { return $Matches[1] }
    }
    return $null
}

$hostName = Get-BlockValue 'HostName'
$user = Get-BlockValue 'User'
$identityRaw = Get-BlockValue 'IdentityFile'
if (-not $user) { throw "No User in the '$Alias' block of $configPath" }
if (-not $identityRaw) { throw "No IdentityFile in the '$Alias' block of $configPath" }
$identity = $identityRaw -replace '^~', $HOME
if (-not (Test-Path $identity)) { throw "Identity file not found: $identity" }

# --- 1. does the alias already work (mDNS name, stable IP, ...)? -----------
if (-not $SkipMdns) {
    & ssh -o BatchMode=yes -o ConnectTimeout=5 $Alias 'echo ok' 2>$null | Out-Null
    if ($LASTEXITCODE -eq 0) {
        Write-Host "Alias '$Alias' already works (HostName: $hostName). Nothing to do."
        exit 0
    }
    Write-Host "Alias '$Alias' did not answer at '$hostName'; scanning the LAN."
}

# --- 2. pick the subnet and scan for port 22 -------------------------------
if (-not $Subnet) {
    if ($hostName -match '^(\d+\.\d+\.\d+)\.\d+$') {
        $Subnet = $Matches[1]
    } else {
        $route = Get-NetRoute -DestinationPrefix '0.0.0.0/0' -ErrorAction SilentlyContinue |
            Sort-Object RouteMetric | Select-Object -First 1
        $addr = Get-NetIPAddress -InterfaceIndex $route.InterfaceIndex -AddressFamily IPv4 -ErrorAction SilentlyContinue |
            Select-Object -First 1
        if (-not $addr) { throw 'Could not derive the subnet from the default route; pass -Subnet' }
        $Subnet = ($addr.IPAddress -split '\.')[0..2] -join '.'
    }
}

Write-Host "Scanning $Subnet.0/24 for port 22 (timeout ${TimeoutMs}ms)..."
$open = @(1..254 | ForEach-Object -Parallel {
    $ip = "$using:Subnet.$_"
    $client = [System.Net.Sockets.TcpClient]::new()
    try {
        if ($client.ConnectAsync($ip, 22).Wait($using:TimeoutMs) -and $client.Connected) { $ip }
    } catch {
    } finally {
        $client.Dispose()
    }
} -ThrottleLimit 64)
if (-not $open) { throw "No host with port 22 open in $Subnet.0/24" }
Write-Host "Port 22 open on: $($open -join ', ')"

# --- 3. find the Mac among the candidates ----------------------------------
$nullDevice = if ($IsWindows) { 'NUL' } else { '/dev/null' }
$found = $null
foreach ($ip in $open) {
    $sshArgs = @(
        '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=4', '-o', 'StrictHostKeyChecking=no',
        '-o', "UserKnownHostsFile=$nullDevice", '-o', 'IdentitiesOnly=yes',
        '-i', $identity, '-l', $user, $ip, 'sw_vers -productVersion'
    )
    $out = & ssh @sshArgs 2>$null
    if ($LASTEXITCODE -eq 0 -and ($out | Select-Object -First 1) -match '^\d+\.\d+') {
        $found = $ip
        break
    }
}
if (-not $found) { throw "No candidate answered as macOS for user '$user' with key $identity" }
Write-Host "Mac found at $found"

# --- 4. rewrite HostName in the alias block --------------------------------
$updated = $false
for ($i = $start + 1; $i -lt $end; $i++) {
    if ($lines[$i] -match '^(\s*HostName\s+).*$') {
        $lines[$i] = $Matches[1] + $found
        $updated = $true
        break
    }
}
if (-not $updated) {
    $before = if ($start -ge 0) { $lines[0..$start] } else { @() }
    $after = if ($start + 1 -lt $lines.Count) { $lines[($start + 1)..($lines.Count - 1)] } else { @() }
    $lines = @($before) + "    HostName $found" + @($after)
}

Copy-Item $configPath "$configPath.bak" -Force
[IO.File]::WriteAllText($configPath, ($lines -join $nl), [Text.UTF8Encoding]::new($false))
Write-Host "Updated HostName to $found in $configPath (backup: config.bak)"
