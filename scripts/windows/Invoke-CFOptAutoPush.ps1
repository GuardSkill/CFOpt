param(
    [string]$DownloadUrl = "https://zip.cm.edu.kg/ip.zip",
    [string]$WorkDir = (Join-Path $env:USERPROFILE "cfopt-auto-push"),
    [string]$CfstPath = "",
    [string[]]$Countries = @("HK", "TW", "JP", "KR", "SG", "PH", "VN", "MY", "KZ", "MN", "IE", "US", "DE", "GB", "NL", "IT"),
    [int]$Port = 0,
    [string]$Ports = "443,2053,2083,2087,2096,8443",
    [string]$DownloadTestUrl = "https://671F0401.bestcf.cmliussss.hidns.vip/__down?bytes=20000000",
    [bool]$EnableBestCfProbe = $true,
    [string]$BestCfProbeHostSuffix = "bestcf.cmliussss.hidns.vip",
    [string]$BestCfIdentityTestUrl = "https://671F0401.bestcf.cmliussss.hidns.vip/ip.json",
    [int]$BestCfProbeConcurrency = 1,
    [string]$ProbeEndpointProvider = "auto",
    [string]$ProbeEndpointRegistry = "",
    [string]$ProbeEndpointReferences = "104.16.0.1,172.64.0.1,103.31.4.1",
    [string]$Owner = "GuardSkill",
    [string]$Repo = "CFOpt",
    [string]$Branch = "main",
    [string]$TargetPath = "CTC_CD.csv",
    [switch]$AutoDetectNetworkIsp,
    [switch]$DetectNetworkIspOnly,
    [ValidateSet("", "ChinaMobile", "ChinaTelecom")]
    [string]$NetworkIspFallback = "",
    [string]$ChinaMobileTargetPath = "CMCC_CD.csv",
    [string]$ChinaTelecomTargetPath = "CTC_CD.csv",
    [string[]]$NetworkIspProbeUrls = @(
        "https://api.ip.sb/geoip",
        "http://ip-api.com/json/?fields=status,query,isp,org,as",
        "https://myip.ipip.net"
    ),
    [string]$ExpectedDirectGateway = "",
    [switch]$RejectFakeIpDns,
    [int]$IntervalDays = 0,
    [int]$IntervalHours = 4,
    [int]$MaxLatencyMs = 420,
    [int]$NearbyPreferredLatencyMs = 0,
    [int]$MinReceived = 1,
    [double]$MinSpeedMbps = 0.03,
    [int]$MaxPerCity = 20,
    [int]$MinNodesPerCountry = 15,
    [int]$CfstThreads = 80,
    [int]$CfstLatencyTestCount = 2,
    [int]$CfstDownloadTestCount = 15,
    [int]$CfstDownloadTestTime = 4,
    [int]$FocusCfstDownloadTestCount = 15,
    [int]$FocusCfstDownloadTestTime = 4,
    [double]$CfstLossRateLimit = 0,
    [bool]$CfstEnforceSpeedLimit = $false,
    [int]$MaxParallelCfst = 1,
    [bool]$TcpPrecheckEnabled = $true,
    [int]$TcpPrecheckMinCandidates = 120,
    [int]$TcpPrecheckTimeoutMs = 800,
    [int]$TcpPrecheckThreads = 128,
    [int]$TcpPrecheckMaxCandidates = 30,
    [switch]$UseProxyForCfst,
    [string]$CountryMinSpeedMBPerSec = "JP=10,US=2,KR=3,HK=2,DE=5,GB=3,SG=5",
    [string]$FocusCountries = "SG,HK,TW,JP,KR,US,DE,GB",
    [string]$TestLocationName = "",
    [string]$CfBestIpBaseUrl = "",
    [int]$CfBestIpPerCountryLimit = 400,
    [bool]$EnableIp164746 = $true,
    [string]$Ip164746Url = "https://ip.164746.xyz/ipTop10.html",
    [int]$Ip164746Limit = 10,
    [string]$Ip164746Country = "JP",
    [bool]$EnableHotPrefixMining = $true,
    [int]$HotPrefixSamples = 4,
    [int]$HotPrefixMaxPrefixesPerCountryPort = 4,
    [string]$HotPrefixCountryMultipliers = "DE=3,HK=2,KR=3",
    [bool]$EnableCtEntryPool = $true,
    [string]$CtEntryCidrs = "104.16.0.0/13,104.24.0.0/14,172.64.0.0/13,162.159.192.0/24,162.159.193.0/24,162.159.195.0/24,198.41.192.0/24,198.41.200.0/24,141.101.115.0/24",
    [int]$CtEntrySamplesPerCidr = 32,
    [ValidateSet('adaptive','hybrid','legacy')]
    [string]$CandidatePoolMode = 'adaptive',
    [int]$AdaptiveMinCandidatesPerWorkItem = 20,
    [bool]$EnableGenericCandidatePool = $true,
    [int]$GenericPoolMaxPrefixes = 96,
    [int]$GenericPoolTopPerSource = 128,
    [int]$ChannelLatencyTopPerCountry = 20,
    [string]$GenericPoolPython = 'python',
    [bool]$EnableDomainCandidatePool = $true,
    [string]$DomainCandidateUrl = 'https://raw.githubusercontent.com/cmliu/CF-Pages-BestCF/main/cf_domains.txt',
    [int]$DomainCandidateTopPerCountry = 5,
    [double]$DomainCandidateTimeout = 1.5,
    [int]$DomainCandidateConcurrency = 32,
    [int]$DomainCandidateAttempts = 0,
    [bool]$EnableGslegeCloudflareIp = $true,
    [string]$GslegeRawBaseUrl = "https://raw.githubusercontent.com/gslege/CloudflareIP/main",
    [string]$GslegeCountries = "JP,SG,US,DE,NL",
    [int]$GslegePerCountryLimit = 20,
    [bool]$IpZipSampleEnabled = $true,
    [int]$IpZipSamplePercent = 40,
    [int]$IpZipCountryMinCandidates = 40,
    [int]$IpZipCountryMaxCandidates = 320,
    [string]$IpZipCountrySampleMultipliers = "KR=2,US=0.5",
    [double]$RollingReplaceFraction = 0.20,
    [double]$MinPublishRetentionRatio = 0.6,
    [int]$Vps789CtLimit = 100,
    [int]$Vps789MaxDxLatencyMs = 260,
    [double]$Vps789MaxDxLossRate = 5,
    [string]$TokenEnvName = "GITHUB_TOKEN_CFOPT",
    [switch]$Force,
    [switch]$DryRun,
    [switch]$SkipUpload,
    [switch]$CfstDebug,
    [switch]$DisableCfBestIp,
    [switch]$EnableVps789Ct,
    [switch]$DisableVps789Ct,
    [switch]$DisableProxyipBest,
    [string]$ProxyipBestSource = "https://zip.cm.edu.kg/all.txt",
    [string]$ProxyipBestTargetPath = "proxyip-best.txt",
    [string]$ProxyipBestCountries = "IE,AT,AU,KR,HK,TW,SG,JP,US,DE,GB",
    [int]$ProxyipBestLimit = 10,
    [string]$ProxyipBestCountryLimits = "HK=50",
    [double]$ProxyipBestTimeout = 3,
    [int]$ProxyipBestWorkers = 32,
    [string]$ProxyipBestCheckerUrl = "https://api.090227.xyz/check",
    [double]$ProxyipBestCheckerMinResponseRatio = 0.5,
    [string]$ProxyipBestFallbackSource = "",
    [double]$ProxyipBestPrefilterTimeout = 0.75,
    [int]$ProxyipBestPrefilterMultiplier = 5,
    [string]$ProxyipBestScript = ""
)

$ErrorActionPreference = "Stop"
if (-not $CfstPath) { $CfstPath = Join-Path $WorkDir "cfst.exe" }
if ($DomainCandidateAttempts -le 0) { $DomainCandidateAttempts = $CfstLatencyTestCount }

$testLocationNameWasExplicit = -not [string]::IsNullOrWhiteSpace($TestLocationName)
if ([string]::IsNullOrWhiteSpace($TestLocationName)) {
    $TestLocationName = "CD"
}
$repoRoot = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
if ([string]::IsNullOrWhiteSpace($ProxyipBestScript)) {
    $ProxyipBestScript = Join-Path $repoRoot "scripts\generate_proxyip_best.py"
}
if ([string]::IsNullOrWhiteSpace($ProxyipBestFallbackSource)) {
    $ProxyipBestFallbackSource = Join-Path $repoRoot "proxyip-best.txt"
}

$zipPath = Join-Path $WorkDir "ip.zip"
$extractDir = Join-Path $WorkDir "extract"
$csvPath = Join-Path $WorkDir "CloudflareSpeedTest.csv"
$vps789CtCsvPath = Join-Path $WorkDir "VPS789_CF_CT_Candidates.csv"
$proxyipBestPath = Join-Path $WorkDir "proxyip-best.txt"
$stateFile = Join-Path $WorkDir "last-success.txt"
$logFile = Join-Path $WorkDir "auto-push.log"

function Write-Log {
    param([string]$Message)

    $line = "{0} {1}" -f (Get-Date -Format "yyyy-MM-dd HH:mm:ss"), $Message
    Write-Host $line
    Add-Content -LiteralPath $logFile -Value $line -Encoding UTF8
}

function Get-EffectivePorts {
    if ($Port -gt 0) {
        return @($Port)
    }

    return @(
        $Ports -split '[,\s]+' |
            Where-Object { -not [string]::IsNullOrWhiteSpace($_) } |
            ForEach-Object { [int]$_ } |
            Where-Object { $_ -gt 0 } |
            Select-Object -Unique
    )
}

function Get-EffectiveFocusCountries {
    return @(
        $FocusCountries -split '[,\s]+' |
            Where-Object { -not [string]::IsNullOrWhiteSpace($_) } |
            ForEach-Object { $_.Trim().ToUpperInvariant() } |
            Select-Object -Unique
    )
}

function Test-DirectGatewayRoute {
    param(
        [Parameter(Mandatory = $true)][string]$Gateway,
        [Parameter(Mandatory = $true)][object[]]$Routes
    )

    $matchingPrefixes = @(
        $Routes |
            Where-Object { [string]$_.NextHop -eq $Gateway } |
            ForEach-Object { [string]$_.DestinationPrefix }
    )
    return (
        $matchingPrefixes -contains '0.0.0.0/0' -or
        (($matchingPrefixes -contains '0.0.0.0/1') -and ($matchingPrefixes -contains '128.0.0.0/1'))
    )
}

function Assert-DirectNetworkPath {
    if (-not [string]::IsNullOrWhiteSpace($ExpectedDirectGateway)) {
        $internetRoutes = @(
            Get-NetRoute -AddressFamily IPv4 -ErrorAction Stop |
                Where-Object { $_.DestinationPrefix -in @('0.0.0.0/0', '0.0.0.0/1', '128.0.0.0/1') }
        )
        if (-not (Test-DirectGatewayRoute -Gateway $ExpectedDirectGateway -Routes $internetRoutes)) {
            $routeDetail = @(
                $internetRoutes |
                    ForEach-Object { "$($_.DestinationPrefix) via $($_.NextHop) on $($_.InterfaceAlias)" }
            ) -join '; '
            throw "Direct-network safety check failed: no complete IPv4 Internet route through expected gateway $ExpectedDirectGateway. Active routes: $routeDetail"
        }
    }

    if ($RejectFakeIpDns) {
        $answers = @(
            Resolve-DnsName -Name 'api.ip.sb' -Type A -DnsOnly -ErrorAction Stop |
                Where-Object { -not [string]::IsNullOrWhiteSpace([string]$_.IPAddress) } |
                ForEach-Object { [string]$_.IPAddress }
        )
        $fakeAnswers = @($answers | Where-Object { $_ -match '^198\.(18|19)\.' })
        if ($fakeAnswers.Count -gt 0) {
            throw "Direct-network safety check failed: system DNS returned OpenClash Fake-IP address(es) for api.ip.sb: $($fakeAnswers -join ', '). Configure the runner to use the primary router DNS."
        }
    }

    if (-not [string]::IsNullOrWhiteSpace($ExpectedDirectGateway) -or $RejectFakeIpDns) {
        Write-Log "Direct-network safety check passed: gateway=$ExpectedDirectGateway; fake_ip_dns_rejected=$([bool]$RejectFakeIpDns)."
    }
}

function Resolve-NetworkIspFromProbeText {
    param([AllowEmptyString()][string]$Text)

    if ([string]::IsNullOrWhiteSpace($Text)) {
        return "Unknown"
    }
    if ($Text -match '(?i)China\s*Mobile|\bCMCC\b|\bAS9808\b|\bAS5604[0-9]\b|\bAS24400\b|\bAS9231\b|移动') {
        return "ChinaMobile"
    }
    if ($Text -match '(?i)China\s*Telecom|ChinaNet|\bAS4134\b|\bAS4809\b|\bAS4812\b|电信') {
        return "ChinaTelecom"
    }
    return "Unknown"
}

function Resolve-CFOptNetworkProfile {
    param(
        [Parameter(Mandatory = $true)][string]$DetectedIsp,
        [string]$MobileTargetPath = "CMCC_CD.csv",
        [string]$TelecomTargetPath = "CTC_CD.csv"
    )

    switch ($DetectedIsp) {
        "ChinaMobile" {
            return [pscustomobject]@{
                Isp = "ChinaMobile"
                TargetPath = $MobileTargetPath
                TestLocationName = "CDCM"
                StateSuffix = "CM"
            }
        }
        "ChinaTelecom" {
            return [pscustomobject]@{
                Isp = "ChinaTelecom"
                TargetPath = $TelecomTargetPath
                TestLocationName = "CD"
                StateSuffix = "CT"
            }
        }
        default {
            throw "Unsupported or unknown direct network ISP '$DetectedIsp'; refusing to select a publication target."
        }
    }
}

function Get-DirectNetworkIsp {
    param(
        [string[]]$ProbeUrls = $NetworkIspProbeUrls,
        [ValidateSet("", "ChinaMobile", "ChinaTelecom")]
        [string]$FallbackIsp = ""
    )

    Add-Type -AssemblyName System.Net.Http
    $observations = [System.Collections.Generic.List[object]]::new()
    $failures = [System.Collections.Generic.List[string]]::new()
    foreach ($probeUrl in @($ProbeUrls)) {
        if ([string]::IsNullOrWhiteSpace($probeUrl)) { continue }
        $handler = [System.Net.Http.HttpClientHandler]::new()
        $handler.UseProxy = $false
        $client = [System.Net.Http.HttpClient]::new($handler)
        $client.Timeout = [TimeSpan]::FromSeconds(10)
        try {
            $text = $client.GetStringAsync($probeUrl).GetAwaiter().GetResult()
            $observations.Add([pscustomobject]@{
                Url = $probeUrl
                Text = $text
                Isp = Resolve-NetworkIspFromProbeText -Text $text
            })
        }
        catch {
            $failures.Add("${probeUrl}: $($_.Exception.Message)")
        }
        finally {
            $client.Dispose()
            $handler.Dispose()
        }
    }

    $recognized = @($observations | Where-Object { $_.Isp -ne "Unknown" })
    $detectedIsps = @($recognized | ForEach-Object { $_.Isp } | Select-Object -Unique)
    if ($detectedIsps.Count -eq 0) {
        $detail = @($observations | ForEach-Object { "$($_.Url)=Unknown" }) + @($failures)
        $detailText = $detail -join '; '
        if (-not [string]::IsNullOrWhiteSpace($FallbackIsp)) {
            return [pscustomobject]@{
                Isp = $FallbackIsp
                PublicIp = ""
                RecognizedProbeCount = 0
                SuccessfulProbeCount = $observations.Count
                FallbackUsed = $true
                DetectionDetail = $detailText
            }
        }
        throw "Direct ISP detection produced no recognized Mobile/Telecom result: $detailText"
    }
    if ($detectedIsps.Count -gt 1) {
        $detail = $recognized | ForEach-Object { "$($_.Url)=$($_.Isp)" }
        throw "Direct ISP probes disagreed; refusing publication: $($detail -join '; ')"
    }

    $combinedText = @($observations | ForEach-Object { $_.Text }) -join "`n"
    $publicIp = ""
    $ipMatch = [regex]::Match($combinedText, '(?<!\d)(?:\d{1,3}\.){3}\d{1,3}(?!\d)')
    if ($ipMatch.Success) { $publicIp = $ipMatch.Value }
    return [pscustomobject]@{
        Isp = $detectedIsps[0]
        PublicIp = $publicIp
        RecognizedProbeCount = $recognized.Count
        SuccessfulProbeCount = $observations.Count
        FallbackUsed = $false
        DetectionDetail = ""
    }
}

function Get-FocusExcludedCountries {
    $focusSet = [System.Collections.Generic.HashSet[string]]::new([System.StringComparer]::OrdinalIgnoreCase)
    foreach ($country in @(Get-EffectiveFocusCountries)) {
        [void]$focusSet.Add($country)
    }

    return @(
        foreach ($country in $Countries) {
            $countryCode = $country.Trim().ToUpperInvariant()
            if (-not [string]::IsNullOrWhiteSpace($countryCode) -and -not $focusSet.Contains($countryCode)) {
                $countryCode
            }
        }
    )
}

function Get-SampledIpZipLines {
    param(
        [string[]]$Lines,
        [string]$Country
    )

    $rows = @(
        foreach ($line in $Lines) {
            $trimmed = $line.Trim()
            if (-not [string]::IsNullOrWhiteSpace($trimmed) -and -not $trimmed.StartsWith("#")) {
                $trimmed
            }
        }
    )

    $count = $rows.Count
    if ($count -eq 0 -or -not $IpZipSampleEnabled) {
        return $rows
    }

    $percent = $IpZipSamplePercent
    if ($percent -le 0 -or $percent -gt 100) {
        $percent = 100
    }

    $multiplier = Get-IpZipCountrySampleMultiplier -Country $Country
    $percent = [Math]::Min(100, $percent * $multiplier)
    $minCount = [Math]::Max(0, [int][Math]::Floor($IpZipCountryMinCandidates * $multiplier))
    $maxCount = [int][Math]::Floor($IpZipCountryMaxCandidates * $multiplier)
    $target = [int][Math]::Ceiling($count * $percent / 100.0)
    if ($target -lt $minCount) {
        $target = $minCount
    }
    if ($maxCount -gt 0 -and $target -gt $maxCount) {
        $target = $maxCount
    }
    if ($target -gt $count) {
        $target = $count
    }
    if ($target -ge $count) {
        return $rows
    }

    $sampled = New-Object System.Collections.Generic.List[string]
    $picked = [System.Collections.Generic.HashSet[int]]::new()
    $step = $count / [double]$target
    for ($i = 1; $i -le $target; $i++) {
        $index = [int][Math]::Floor(($i - 1) * $step)
        if ($index -ge $count) {
            $index = $count - 1
        }
        if ($picked.Add($index)) {
            $sampled.Add($rows[$index]) | Out-Null
        }
    }

    return $sampled.ToArray()
}

function Get-IpZipCountrySampleMultiplier {
    param([string]$Country)

    foreach ($item in @($IpZipCountrySampleMultipliers -split '[,\s]+')) {
        if ([string]::IsNullOrWhiteSpace($item) -or -not $item.Contains("=")) {
            continue
        }
        $parts = $item.Split("=", 2)
        $key = $parts[0].Trim()
        $value = 0.0
        if ($key.Equals($Country, [System.StringComparison]::OrdinalIgnoreCase) -and [double]::TryParse($parts[1].Trim(), [ref]$value) -and $value -gt 0) {
            return $value
        }
    }

    return 1.0
}

function Test-IntervalGate {
    if ($Force -or $DryRun) {
        return $true
    }

    if (-not (Test-Path -LiteralPath $stateFile)) {
        return $true
    }

    $lastText = Get-Content -LiteralPath $stateFile -Raw
    $lastRun = [datetime]::Parse($lastText.Trim())
    if ($IntervalDays -gt 0) {
        $IntervalHours = $IntervalDays * 24
    }
    $nextRun = $lastRun.AddHours($IntervalHours)

    if ((Get-Date) -lt $nextRun) {
        Write-Log "Skipped. Last successful run was $lastRun. Next run after $nextRun."
        return $false
    }

    return $true
}

function Get-GitHubToken {
    $token = [Environment]::GetEnvironmentVariable($TokenEnvName, "Process")
    if ([string]::IsNullOrWhiteSpace($token)) {
        $token = [Environment]::GetEnvironmentVariable($TokenEnvName, "User")
    }
    if ([string]::IsNullOrWhiteSpace($token)) {
        $token = [Environment]::GetEnvironmentVariable($TokenEnvName, "Machine")
    }
    if ([string]::IsNullOrWhiteSpace($token)) {
        throw "Missing GitHub token. Set $TokenEnvName in the process, user, or machine environment."
    }
    return $token
}

function Resolve-CountryFile {
    param(
        [string]$Country,
        [System.IO.FileInfo[]]$Files
    )

    $fileName = "$Country.txt"
    $matches = @($Files | Where-Object { $_.Name -ieq $fileName })
    if ($matches.Count -eq 0) {
        throw "Country file not found in extracted zip: $fileName"
    }

    return $matches[0]
}

function Join-ProcessArguments {
    param([string[]]$Arguments)

    return ($Arguments | ForEach-Object {
        if ($_ -match '[\s"]') {
            '"' + ($_ -replace '"', '\"') + '"'
        }
        else {
            $_
        }
    }) -join " "
}

function Convert-ToNumber {
    param([string]$Value)

    $normalized = ($Value -replace "%", "").Trim()
    if ([string]::IsNullOrWhiteSpace($normalized)) {
        return $null
    }

    $culture = [System.Globalization.CultureInfo]::InvariantCulture
    $result = 0.0
    if ([double]::TryParse($normalized, [System.Globalization.NumberStyles]::Float, $culture, [ref]$result)) {
        return $result
    }

    return $null
}

function ConvertFrom-CountryMinSpeedMap {
    param(
        [string]$Value,
        [string[]]$AllowedCountries
    )

    $floors = [System.Collections.Generic.Dictionary[string, double]]::new([System.StringComparer]::OrdinalIgnoreCase)
    if ([string]::IsNullOrWhiteSpace($Value)) {
        return $floors
    }

    $allowed = [System.Collections.Generic.HashSet[string]]::new([System.StringComparer]::OrdinalIgnoreCase)
    foreach ($country in $AllowedCountries) {
        $countryCode = $country.Trim().ToUpperInvariant()
        if (-not [string]::IsNullOrWhiteSpace($countryCode)) {
            [void]$allowed.Add($countryCode)
        }
    }

    foreach ($rawPair in $Value.Split(',')) {
        $pair = $rawPair.Trim()
        $parts = $pair -split '=', 3
        if ([string]::IsNullOrWhiteSpace($pair) -or $parts.Count -ne 2) {
            throw "Invalid country speed floor entry: $rawPair"
        }

        $countryCode = $parts[0].Trim().ToUpperInvariant()
        $speedText = $parts[1].Trim()
        if ($countryCode -notmatch '^[A-Z]{2}$' -or -not $allowed.Contains($countryCode)) {
            throw "Invalid country speed floor country: $countryCode"
        }

        $speed = 0.0
        if ($speedText -notmatch '^(?:[0-9]+(?:\.[0-9]+)?|\.[0-9]+)$' -or -not [double]::TryParse($speedText, [System.Globalization.NumberStyles]::Float, [System.Globalization.CultureInfo]::InvariantCulture, [ref]$speed) -or [double]::IsNaN($speed) -or [double]::IsInfinity($speed)) {
            throw "Invalid country speed floor value: $speedText"
        }
        if ($floors.ContainsKey($countryCode)) {
            throw "Duplicate country speed floor: $countryCode"
        }
        $floors.Add($countryCode, $speed)
    }

    return $floors
}

function Get-CityKeyFromRemark {
    param([string]$Remark)

    if ([string]::IsNullOrWhiteSpace($Remark)) {
        return ""
    }

    $trimmed = $Remark.Trim()
    if ($trimmed -match '\b([A-Za-z]{2})\b') {
        return $Matches[1].ToUpperInvariant()
    }

    return ""
}

function Get-CountryFromColo {
    param([string]$Colo)
    $code = $Colo.Trim().ToUpperInvariant()
    $map = @{
        NRT='JP'; KIX='JP'; FUK='JP'; OKA='JP'
        SIN='SG'; HKG='HK'; ICN='KR'; TPE='TW'; KHH='TW'
        MNL='PH'; CEB='PH'; SGN='VN'; HAN='VN'; KUL='MY'; PEN='MY'
        ALA='KZ'; NQZ='KZ'; ULN='MN'; DUB='IE'
        FRA='DE'; TXL='DE'; BER='DE'; MUC='DE'; DUS='DE'; HAM='DE'
        LHR='GB'; MAN='GB'; EDI='GB'; AMS='NL'; MXP='IT'; FCO='IT'
        LAX='US'; SJC='US'; SEA='US'; PDX='US'; PHX='US'; DEN='US'; DFW='US'; ORD='US'; ATL='US'; MIA='US'; IAD='US'; EWR='US'; JFK='US'; BOS='US'
    }
    if ($map.ContainsKey($code)) { return $map[$code] }
    return ''
}

function Get-CountryFlag {
    param([string]$Code)

    switch ($Code.ToUpperInvariant()) {
        "AT" { return "🇦🇹" }
        "AU" { return "🇦🇺" }
        "CT" { return "🇨🇳" }
        "DE" { return "🇩🇪" }
        "GB" { return "🇬🇧" }
        "HK" { return "🇭🇰" }
        "IE" { return "🇮🇪" }
        "IT" { return "🇮🇹" }
        "JP" { return "🇯🇵" }
        "KR" { return "🇰🇷" }
        "KZ" { return "🇰🇿" }
        "MN" { return "🇲🇳" }
        "MY" { return "🇲🇾" }
        "NL" { return "🇳🇱" }
        "PH" { return "🇵🇭" }
        "SG" { return "🇸🇬" }
        "US" { return "🇺🇸" }
        "VN" { return "🇻🇳" }
        default { return "" }
    }
}

function Get-PreviousCsvEntries {
    $rawUrl = "https://raw.githubusercontent.com/$Owner/$Repo/$Branch/$TargetPath"
    $entries = New-Object System.Collections.Generic.List[object]

    try {
        Write-Log "Fetching previous CSV for rolling retest: $rawUrl"
        $text = (Invoke-WebRequest -Uri $rawUrl -UseBasicParsing -TimeoutSec 30).Content
        $lines = @($text -split "`r?`n" | Where-Object { -not [string]::IsNullOrWhiteSpace($_) })
        foreach ($line in ($lines | Select-Object -Skip 1)) {
            $columns = $line -split ","
            if ($columns.Count -lt 4) {
                continue
            }

            $ip = $columns[0].Trim()
            $portText = $columns[1].Trim()
            $cityKey = Get-CityKeyFromRemark -Remark $columns[3]
            $dataCenter = if ($columns.Count -gt 2) { $columns[2].Trim() } else { '' }
            $coloCountry = Get-CountryFromColo -Colo $dataCenter
            if (-not [string]::IsNullOrWhiteSpace($coloCountry)) { $cityKey = $coloCountry }
            $portValue = 0
            if ($ip -match '^(?:\d{1,3}\.){3}\d{1,3}$' -and [int]::TryParse($portText, [ref]$portValue) -and -not [string]::IsNullOrWhiteSpace($cityKey)) {
                $entries.Add([pscustomobject]@{
                    Ip = $ip
                    Port = $portValue
                    City = $cityKey
                    DataCenter = $dataCenter
                    Tls = if ($columns.Count -gt 4) { $columns[4].Trim() } else { 'true' }
                    Sent = if ($columns.Count -gt 5) { $columns[5].Trim() } else { '2' }
                    Received = if ($columns.Count -gt 6) { $columns[6].Trim() } else { '2' }
                    Loss = if ($columns.Count -gt 7) { $columns[7].Trim() } else { '0.00' }
                    Latency = if ($columns.Count -gt 8) { $columns[8].Trim() } else { '999' }
                    Speed = if ($columns.Count -gt 9) { $columns[9].Trim() } else { '0' }
                }) | Out-Null
            }
        }
        Write-Log "Loaded $($entries.Count) previous CSV nodes for rolling retest."
    }
    catch {
        Write-Log "WARN: Failed to fetch previous CSV for rolling retest: $($_.Exception.Message)"
    }

    return $entries.ToArray()
}

function Update-ZipCache {
    $tempZipPath = Join-Path $WorkDir "ip.download.zip"

    if (Test-Path -LiteralPath $tempZipPath) {
        Remove-Item -LiteralPath $tempZipPath -Force
    }

    try {
        Write-Log "Downloading $DownloadUrl"
        Invoke-WebRequest -Uri $DownloadUrl -OutFile $tempZipPath -UseBasicParsing
        Move-Item -LiteralPath $tempZipPath -Destination $zipPath -Force
        Write-Log "Downloaded zip cache: $zipPath"
    }
    catch {
        if (Test-Path -LiteralPath $tempZipPath) {
            Remove-Item -LiteralPath $tempZipPath -Force -ErrorAction SilentlyContinue
        }

        if (Test-Path -LiteralPath $zipPath) {
            Write-Log "WARN: Download failed: $($_.Exception.Message)"
            Write-Log "WARN: Reusing existing zip cache: $zipPath"
            return
        }

        throw
    }
}

function Get-Vps789CtIps {
    if ((-not $EnableVps789Ct) -or $DisableVps789Ct) {
        Write-Log "vps789 CT candidate source disabled."
        return @()
    }

    try {
        Write-Log "Fetching vps789 Cloudflare CT candidates."
        $response = Invoke-RestMethod -Uri "https://vps789.com/openApi/cfIpApi" -UseBasicParsing -TimeoutSec 30
        $items = @($response.data.CT)
        if ($items.Count -eq 0) {
            Write-Log "WARN: vps789 CT API returned no candidates."
            return @()
        }

        $filtered = @(
            $items |
                Where-Object {
                    $_.ip -match '^(?:\d{1,3}\.){3}\d{1,3}$' -and
                    [double]$_.dxLatencyAvg -le $Vps789MaxDxLatencyMs -and
                    [double]$_.dxPkgLostRateAvg -le $Vps789MaxDxLossRate
                } |
                Sort-Object @{ Expression = "dxPkgLostRateAvg"; Descending = $false }, @{ Expression = "dxLatencyAvg"; Descending = $false }, @{ Expression = "avgScore"; Descending = $false } |
                Select-Object -First $Vps789CtLimit
        )

        $candidateLines = New-Object System.Collections.Generic.List[string]
        $candidateLines.Add("No,IP,Line,DXLatencyMs,DXLossRate,LTLatencyMs,LTLossRate,YDLatencyMs,YDLossRate,UpdatedAt,Remark")
        $index = 0
        foreach ($item in $filtered) {
            $index++
            $remark = "CT{0:00}" -f $index
            $candidateLines.Add(("{0},{1},CT,{2},{3},{4},{5},{6},{7},{8},{9}" -f
                $remark,
                $item.ip,
                $item.dxLatencyAvg,
                $item.dxPkgLostRateAvg,
                $item.ltLatencyAvg,
                $item.ltPkgLostRateAvg,
                $item.ydLatencyAvg,
                $item.ydPkgLostRateAvg,
                $item.createdTime,
                "vps789-ct"))
        }
        [System.IO.File]::WriteAllLines($vps789CtCsvPath, $candidateLines.ToArray(), (New-Object System.Text.UTF8Encoding($false)))

        Write-Log "Fetched $($filtered.Count) vps789 CT candidates. Exported $vps789CtCsvPath."
        return $filtered
    }
    catch {
        Write-Log "WARN: Failed to fetch vps789 CT candidates: $($_.Exception.Message)"
        return @()
    }
}

function Get-CfBestIpCountryFromTag {
    param([string]$Tag)

    # ip_all.txt uses #KR-score0.1974, not just #KR.
    if ($Tag -match '^(?<country>[A-Za-z]{2})(?:-score[0-9]+(?:\.[0-9]+)?)?$') {
        return $Matches.country.ToUpperInvariant()
    }
    return ''
}

function Get-CfBestIpCandidates {
    if ($DisableCfBestIp -or [string]::IsNullOrWhiteSpace($CfBestIpBaseUrl)) {
        Write-Log "cf-bestip candidate source disabled."
        return @()
    }

    $effectivePortSet = [System.Collections.Generic.HashSet[int]]::new()
    foreach ($portValue in @(Get-EffectivePorts)) {
        [void]$effectivePortSet.Add([int]$portValue)
    }
    $candidates = New-Object System.Collections.Generic.List[object]
    $allCfBestIpText = $null
    foreach ($country in $Countries) {
        $countryCode = $country.Trim().ToUpperInvariant()
        if ([string]::IsNullOrWhiteSpace($countryCode)) {
            continue
        }

        $url = "{0}/ip_{1}.txt" -f $CfBestIpBaseUrl.TrimEnd("/"), $countryCode
        try {
            Write-Log "Fetching cf-bestip candidates: $url"
            $filterCountry = $false
            try {
                $text = (Invoke-WebRequest -Uri $url -UseBasicParsing -TimeoutSec 30).Content
            }
            catch {
                $allUrl = "{0}/ip_all.txt" -f $CfBestIpBaseUrl.TrimEnd("/")
                Write-Log "cf-bestip has no per-country file for $countryCode; falling back to $allUrl."
                if ($null -eq $allCfBestIpText) {
                    $allCfBestIpText = (Invoke-WebRequest -Uri $allUrl -UseBasicParsing -TimeoutSec 30).Content
                }
                $text = $allCfBestIpText
                $filterCountry = $true
            }
            $countsByPort = @{}
            foreach ($line in ($text -split "`r?`n")) {
                $trimmed = $line.Trim()
                if ($trimmed -match '^(?<ip>(?:\d{1,3}\.){3}\d{1,3}):(?<port>\d+)#(?<region>[A-Za-z0-9_.-]+)') {
                    $tagCountry = Get-CfBestIpCountryFromTag -Tag $Matches.region
                    if ($filterCountry -and $tagCountry -ne $countryCode) {
                        continue
                    }
                    $candidatePort = [int]$Matches.port
                    if (-not $effectivePortSet.Contains($candidatePort)) {
                        continue
                    }
                    if (-not $countsByPort.ContainsKey($candidatePort)) {
                        $countsByPort[$candidatePort] = 0
                    }
                    if ($countsByPort[$candidatePort] -ge $CfBestIpPerCountryLimit) {
                        continue
                    }
                    $candidates.Add([pscustomobject]@{
                        Ip = $Matches.ip
                        Port = $candidatePort
                        City = $countryCode
                    }) | Out-Null
                    $countsByPort[$candidatePort]++
                }
            }
            $countForCountry = 0
            foreach ($value in $countsByPort.Values) {
                $countForCountry += [int]$value
            }
            Write-Log "Fetched $countForCountry cf-bestip candidates for $countryCode across configured ports."
        }
        catch {
            Write-Log "WARN: Failed to fetch cf-bestip candidates for $countryCode`: $($_.Exception.Message)"
        }
    }

    Write-Log "Fetched $($candidates.Count) cf-bestip candidates in total."
    return $candidates.ToArray()
}

function Test-StrictIpv4 {
    param([string]$Value)

    if ([string]::IsNullOrWhiteSpace($Value) -or $Value -notmatch '^(?:\d{1,3}\.){3}\d{1,3}$') {
        return $false
    }
    foreach ($part in $Value.Split('.')) {
        $octet = 0
        if (-not [int]::TryParse($part, [ref]$octet) -or $octet -lt 0 -or $octet -gt 255) {
            return $false
        }
    }
    return $true
}

function ConvertFrom-Ip164746Text {
    param(
        [string]$Text,
        [int]$Limit = $Ip164746Limit,
        [string]$Country = $Ip164746Country
    )

    if ($Limit -le 0) {
        return @()
    }
    $countryCode = $Country.Trim().ToUpperInvariant()
    if ($countryCode -notmatch '^[A-Z]{2}$') {
        throw "Invalid ip.164746.xyz country code: $Country"
    }
    $seen = [System.Collections.Generic.HashSet[string]]::new([System.StringComparer]::OrdinalIgnoreCase)
    $candidates = New-Object System.Collections.Generic.List[object]
    foreach ($token in @($Text -split '[,;\s]+')) {
        $ip = $token.Trim()
        if (-not (Test-StrictIpv4 -Value $ip) -or -not $seen.Add($ip)) {
            continue
        }
        $candidates.Add([pscustomobject]@{ Ip = $ip; Port = 443; City = $countryCode }) | Out-Null
        if ($candidates.Count -ge $Limit) {
            break
        }
    }
    return $candidates.ToArray()
}

function Get-Ip164746Candidates {
    if (-not $EnableIp164746) {
        Write-Log "ip.164746.xyz candidate source disabled."
        return @()
    }
    try {
        Write-Log "Fetching ip.164746.xyz candidates: $Ip164746Url"
        $text = (Invoke-WebRequest -Uri $Ip164746Url -UseBasicParsing -TimeoutSec 30).Content
        $candidates = @(ConvertFrom-Ip164746Text -Text $text -Limit $Ip164746Limit -Country $Ip164746Country)
        Write-Log "Fetched $($candidates.Count) ip.164746.xyz candidates for $($Ip164746Country.Trim().ToUpperInvariant()) on port 443."
        return $candidates
    }
    catch {
        Write-Log "WARN: Failed to fetch ip.164746.xyz candidates: $($_.Exception.Message)"
        return @()
    }
}

function ConvertFrom-GslegeCountryText {
    param([string]$Text, [string]$Country, [int]$Limit = 20)
    $result = [System.Collections.Generic.List[object]]::new()
    $seen = [System.Collections.Generic.HashSet[string]]::new([System.StringComparer]::OrdinalIgnoreCase)
    foreach ($line in @($Text -split "`r?`n")) {
        if ($line -notmatch '^\s*((?:\d{1,3}\.){3}\d{1,3})') { continue }
        $ip = $Matches[1]
        if ((Test-StrictIpv4 -Value $ip) -and $seen.Add($ip)) {
            $result.Add([pscustomobject]@{ Ip = $ip; Port = 443; City = $Country.Trim().ToUpperInvariant() }) | Out-Null
            if ($result.Count -ge [math]::Max(1, $Limit)) { break }
        }
    }
    return $result.ToArray()
}

function Get-GslegeCloudflareIpCandidates {
    if (-not $EnableGslegeCloudflareIp) {
        Write-Log "gslege/CloudflareIP candidate source disabled."
        return @()
    }
    $result = [System.Collections.Generic.List[object]]::new()
    foreach ($country in @($GslegeCountries -split '[,\s]+' | Where-Object { $_ })) {
        $code = $country.Trim().ToUpperInvariant()
        try {
            $url = "$($GslegeRawBaseUrl.TrimEnd('/'))/$code.txt"
            $text = (Invoke-WebRequest -Uri $url -UseBasicParsing -TimeoutSec 20).Content
            foreach ($candidate in @(ConvertFrom-GslegeCountryText -Text $text -Country $code -Limit $GslegePerCountryLimit)) {
                $result.Add($candidate) | Out-Null
            }
        }
        catch { Write-Log "WARN: Failed to fetch gslege/CloudflareIP $code candidates: $($_.Exception.Message)" }
    }
    Write-Log "Fetched $($result.Count) gslege/CloudflareIP candidates across $GslegeCountries on port 443."
    return $result.ToArray()
}

function Get-HotPrefixMiningCandidates {
    param([object[]]$SeedCandidates = @())
    if (-not $EnableHotPrefixMining) { return @() }
    $prefixesByPool = @{}
    foreach ($seed in @($SeedCandidates)) {
        $ip = [string]$seed.Ip
        $city = ([string]$seed.City).Trim().ToUpperInvariant()
        $seedPort = if ($null -ne $seed.Port) { [int]$seed.Port } else { 443 }
        if (-not (Test-StrictIpv4 -Value $ip) -or [string]::IsNullOrWhiteSpace($city)) { continue }
        $poolKey = "$city|$seedPort"
        if (-not $prefixesByPool.ContainsKey($poolKey)) { $prefixesByPool[$poolKey] = [System.Collections.Generic.List[string]]::new() }
        $prefix = $ip -replace '\d+$', ''
        $multiplier = 1
        foreach ($entry in @($HotPrefixCountryMultipliers -split '[,\s]+' | Where-Object { $_ })) {
            if ($entry -match '^([A-Za-z]{2})=(\d+)$' -and $Matches[1].ToUpperInvariant() -eq $city) { $multiplier = [math]::Max(1,[int]$Matches[2]); break }
        }
        if (-not $prefixesByPool[$poolKey].Contains($prefix) -and $prefixesByPool[$poolKey].Count -lt ([math]::Max(1, $HotPrefixMaxPrefixesPerCountryPort) * $multiplier)) {
            $prefixesByPool[$poolKey].Add($prefix)
        }
    }
    $result = [System.Collections.Generic.List[object]]::new()
    $seen = [System.Collections.Generic.HashSet[string]]::new([System.StringComparer]::OrdinalIgnoreCase)
    $count = [math]::Min(254, [math]::Max(1, $HotPrefixSamples))
    $rotation = (Get-Date).DayOfYear % 254
    foreach ($poolKey in @($prefixesByPool.Keys | Sort-Object)) {
        $poolParts = $poolKey -split '\|'
        $poolMultiplier = 1
        foreach ($entry in @($HotPrefixCountryMultipliers -split '[,\s]+' | Where-Object { $_ })) {
            if ($entry -match '^([A-Za-z]{2})=(\d+)$' -and $Matches[1].ToUpperInvariant() -eq $poolParts[0]) { $poolMultiplier = [math]::Max(1,[int]$Matches[2]); break }
        }
        foreach ($prefix in $prefixesByPool[$poolKey]) {
            $poolCount = [math]::Min(254, $count * $poolMultiplier)
            for ($index = 0; $index -lt $poolCount; $index++) {
                $hostPart = (($rotation + [math]::Floor($index * 254 / $poolCount)) % 254) + 1
                $ip = "$prefix$hostPart"
                $uniqueKey = "$ip|$($poolParts[1])|$($poolParts[0])"
                if ($seen.Add($uniqueKey)) { $result.Add([pscustomobject]@{ Ip = $ip; Port = [int]$poolParts[1]; City = $poolParts[0] }) | Out-Null }
            }
        }
    }
    return $result.ToArray()
}

function ConvertTo-Ipv4UInt32 {
    param([string]$Ip)
    if (-not (Test-StrictIpv4 -Value $Ip)) { throw "Invalid IPv4 address: $Ip" }
    $parts = @($Ip -split '\.' | ForEach-Object { [uint64][int]$_ })
    return [uint64](($parts[0] * 16777216) + ($parts[1] * 65536) + ($parts[2] * 256) + $parts[3])
}

function ConvertFrom-Ipv4UInt32 {
    param([uint64]$Value)
    return "$(($Value -shr 24) -band 255).$(($Value -shr 16) -band 255).$(($Value -shr 8) -band 255).$($Value -band 255)"
}

function Get-CtEntryPoolCandidates {
    param([int[]]$SelectedPorts)
    if (-not $EnableCtEntryPool) { return @() }
    $ips = [System.Collections.Generic.List[string]]::new()
    $seenIps = [System.Collections.Generic.HashSet[string]]::new([System.StringComparer]::OrdinalIgnoreCase)
    $sampleCount = [math]::Max(1, $CtEntrySamplesPerCidr)
    $rotation = (Get-Date).DayOfYear
    foreach ($cidr in @($CtEntryCidrs -split '[,\s]+' | Where-Object { $_ })) {
        if ($cidr -notmatch '^((?:\d{1,3}\.){3}\d{1,3})/(\d|[12]\d|3[0-2])$') { throw "Invalid CT entry CIDR: $cidr" }
        $base = ConvertTo-Ipv4UInt32 -Ip $Matches[1]
        $prefixLength = [int]$Matches[2]
        $size = [uint64][math]::Pow(2, 32 - $prefixLength)
        $network = [uint64]([math]::Floor($base / $size) * $size)
        $usable = if ($size -gt 2) { $size - 2 } else { $size }
        for ($index = 0; $index -lt $sampleCount; $index++) {
            $offset = if ($size -gt 2) { 1 + (($rotation + [uint64][math]::Floor($index * $usable / $sampleCount)) % $usable) } else { ($rotation + $index) % $size }
            $ip = ConvertFrom-Ipv4UInt32 -Value ($network + $offset)
            if ($seenIps.Add($ip)) { $ips.Add($ip) }
        }
    }
    $result = [System.Collections.Generic.List[object]]::new()
    foreach ($portValue in $SelectedPorts) {
        foreach ($ip in $ips) { $result.Add([pscustomobject]@{ Ip = $ip; Port = $portValue; City = 'CT-SEED' }) | Out-Null }
    }
    return $result.ToArray()
}

function Get-GenericCandidatePool {
    param([int[]]$SelectedPorts)
    $outputPath = Join-Path $WorkDir 'generic-candidates.csv'
    if (Test-Path -LiteralPath $outputPath) { Remove-Item -LiteralPath $outputPath -Force }
    if (-not $EnableGenericCandidatePool) { return @() }
    $helper = Join-Path $repoRoot 'scripts\generic_candidate_pool.py'
    if (-not (Test-Path -LiteralPath $helper) -or -not (Get-Command $GenericPoolPython -ErrorAction SilentlyContinue)) {
        Write-Log 'WARN: Generic candidate pool helper or Python is unavailable; continuing without it.'
        return @()
    }
    try {
        $stderrPath = Join-Path $WorkDir 'generic-pool-stderr.log'
        $arguments = Join-ProcessArguments -Arguments @($helper, '--ports', ($SelectedPorts -join ','), '--output', $outputPath, '--max-prefixes', ([string]$GenericPoolMaxPrefixes), '--top-per-source', ([string]$GenericPoolTopPerSource))
        $process = Start-Process -FilePath (Get-Command $GenericPoolPython).Source -ArgumentList $arguments -RedirectStandardError $stderrPath -NoNewWindow -Wait -PassThru
        if (Test-Path -LiteralPath $stderrPath) { Get-Content -LiteralPath $stderrPath | ForEach-Object { Write-Log "generic-pool: $_" } }
        if ($process.ExitCode -ne 0) { throw "helper exited with code $($process.ExitCode)" }
        $candidates = @(
            Get-Content -LiteralPath $outputPath -ErrorAction Stop | ForEach-Object {
                $fields = $_ -split ',', 3
                $portValue = 0
                if ($fields.Count -eq 3 -and (Test-StrictIpv4 -Value $fields[0]) -and [int]::TryParse($fields[1], [ref]$portValue) -and $SelectedPorts -contains $portValue -and $fields[2] -match '^generic-(?:cm|as13335|as209242)$') {
                    [pscustomobject]@{ Ip = $fields[0]; Port = $portValue; Source = $fields[2] }
                }
            }
        )
        Write-Log "Prepared $($candidates.Count) latency-ranked generic candidates across configured ports."
        return $candidates
    }
    catch {
        Write-Log "WARN: Generic candidate pool failed; continuing without it: $($_.Exception.Message)"
        return @()
    }
}

function New-PortWorkItem {
    param(
        [int]$CurrentPort,
        [object[]]$Vps789CtIps,
        [object[]]$CfBestIpCandidates,
        [object[]]$Ip164746Candidates = @(),
        [object[]]$GslegeCandidates = @(),
        [object[]]$HotPrefixMiningCandidates = @(),
        [object[]]$CtEntryPoolCandidates = @(),
        [object[]]$PreviousCsvEntries,
        [string[]]$SelectedCountries = $Countries,
        [string]$ScopeName = "all",
        [bool]$IncludeVps789Ct = $true
    )

    $portDir = Join-Path $extractDir ([string]$CurrentPort)
    if (-not (Test-Path -LiteralPath $portDir)) {
        Write-Log "WARN: Port folder not found in extracted zip: $portDir. Skipping port $CurrentPort."
        return $null
    }

    Write-Log "Using IP files from zip port folder: $portDir"
    $allTxtFiles = @(Get-ChildItem -LiteralPath $portDir -File -Filter "*.txt")
    if ($allTxtFiles.Count -eq 0) {
        Write-Log "WARN: No .txt files found for port $CurrentPort. Skipping."
        return $null
    }

    $selectedFiles = foreach ($country in $SelectedCountries) {
        try {
            Resolve-CountryFile -Country $country -Files $allTxtFiles
        }
        catch {
            Write-Log "WARN: $($_.Exception.Message). Skipping $country on port $CurrentPort."
        }
    }

    if (@($selectedFiles).Count -eq 0) {
        Write-Log "WARN: None of the requested country files were found for port $CurrentPort."
        return $null
    }

    $safeScopeName = $ScopeName -replace '[^A-Za-z0-9_-]', '_'
    $selectedIpPath = Join-Path $WorkDir "selected-ip-$CurrentPort-$safeScopeName.txt"
    $selectedIpCityMapPath = Join-Path $WorkDir "selected-ip-city-map-$CurrentPort-$safeScopeName.csv"
    $portCsvPath = Join-Path $WorkDir "CloudflareSpeedTest-$CurrentPort-$safeScopeName.csv"
    foreach ($path in @($selectedIpPath, $selectedIpCityMapPath, $portCsvPath)) {
        if (Test-Path -LiteralPath $path) {
            Remove-Item -LiteralPath $path -Force
        }
    }

    $seenIps = [System.Collections.Generic.HashSet[string]]::new([System.StringComparer]::OrdinalIgnoreCase)
    $ipZipAdded = 0
    function Add-IpZipCandidates {
        foreach ($file in $selectedFiles) {
            $city = [System.IO.Path]::GetFileNameWithoutExtension($file.Name)
            $sampledLines = @(Get-SampledIpZipLines -Lines @(Get-Content -LiteralPath $file.FullName) -Country $city)
            foreach ($ipLine in $sampledLines) {
                if ($seenIps.Add($ipLine)) {
                    Add-Content -LiteralPath $selectedIpPath -Value $ipLine -Encoding ASCII
                    Add-Content -LiteralPath $selectedIpCityMapPath -Value "$ipLine,$city,ip.zip" -Encoding ASCII
                    $script:__cfoptIpZipAdded++
                }
            }
        }
    }
    $script:__cfoptIpZipAdded = 0
    if ($CandidatePoolMode -in @('legacy','hybrid')) { Add-IpZipCandidates }

    $selectedCountrySet = [System.Collections.Generic.HashSet[string]]::new([System.StringComparer]::OrdinalIgnoreCase)
    foreach ($country in $SelectedCountries) {
        [void]$selectedCountrySet.Add($country.Trim())
    }

    $previousAdded = 0
    foreach ($entry in @($PreviousCsvEntries)) {
        if ($entry.Port -ne $CurrentPort) {
            continue
        }
        if (-not $selectedCountrySet.Contains([string]$entry.City)) {
            continue
        }
        $ip = [string]$entry.Ip
        if ([string]::IsNullOrWhiteSpace($ip)) {
            continue
        }
        $ip = $ip.Trim()
        if ($seenIps.Add($ip)) {
            Add-Content -LiteralPath $selectedIpPath -Value $ip -Encoding ASCII
            $previousAdded++
        }
        Add-Content -LiteralPath $selectedIpCityMapPath -Value "$ip,$($entry.City),previous" -Encoding ASCII
    }

    $cfBestIpAdded = 0
    foreach ($candidate in $(if ($CandidatePoolMode -ne 'legacy') { @($CfBestIpCandidates) } else { @() })) {
        if ($candidate.Port -ne $CurrentPort) {
            continue
        }
        if (-not $selectedCountrySet.Contains([string]$candidate.City)) {
            continue
        }
        $ip = [string]$candidate.Ip
        if ([string]::IsNullOrWhiteSpace($ip)) {
            continue
        }
        $ip = $ip.Trim()
        if ($seenIps.Add($ip)) {
            Add-Content -LiteralPath $selectedIpPath -Value $ip -Encoding ASCII
            $cfBestIpAdded++
        }
        Add-Content -LiteralPath $selectedIpCityMapPath -Value "$ip,$($candidate.City),cf-bestip" -Encoding ASCII
    }

    $ip164746Added = 0
    foreach ($candidate in $(if ($CandidatePoolMode -ne 'legacy') { @($Ip164746Candidates) } else { @() })) {
        if ($candidate.Port -ne $CurrentPort -or -not $selectedCountrySet.Contains([string]$candidate.City)) {
            continue
        }
        $ip = [string]$candidate.Ip
        if (-not (Test-StrictIpv4 -Value $ip)) {
            continue
        }
        if ($seenIps.Add($ip)) {
            Add-Content -LiteralPath $selectedIpPath -Value $ip -Encoding ASCII
            $ip164746Added++
        }
        Add-Content -LiteralPath $selectedIpCityMapPath -Value "$ip,$($candidate.City),ip164746" -Encoding ASCII
    }

    $gslegeAdded = 0
    foreach ($candidate in $(if ($CandidatePoolMode -ne 'legacy') { @($GslegeCandidates) } else { @() })) {
        if ($candidate.Port -ne $CurrentPort -or -not $selectedCountrySet.Contains([string]$candidate.City)) { continue }
        $ip = [string]$candidate.Ip
        if (-not (Test-StrictIpv4 -Value $ip)) { continue }
        if ($seenIps.Add($ip)) {
            Add-Content -LiteralPath $selectedIpPath -Value $ip -Encoding ASCII
            $gslegeAdded++
        }
        Add-Content -LiteralPath $selectedIpCityMapPath -Value "$ip,$($candidate.City),gslege" -Encoding ASCII
    }

    $hotMineAdded = 0
    foreach ($candidate in $(if ($CandidatePoolMode -ne 'legacy') { @($HotPrefixMiningCandidates) } else { @() })) {
        if ($candidate.Port -ne $CurrentPort -or -not $selectedCountrySet.Contains([string]$candidate.City)) { continue }
        $ip = [string]$candidate.Ip
        if (-not (Test-StrictIpv4 -Value $ip)) { continue }
        if ($seenIps.Add($ip)) { Add-Content -LiteralPath $selectedIpPath -Value $ip -Encoding ASCII; $hotMineAdded++ }
        Add-Content -LiteralPath $selectedIpCityMapPath -Value "$ip,$($candidate.City),hot-mine" -Encoding ASCII
    }

    $ctEntryAdded = 0
    if ($ScopeName -eq 'all') {
        foreach ($candidate in @($CtEntryPoolCandidates)) {
            if ($candidate.Port -ne $CurrentPort) { continue }
            $ip = [string]$candidate.Ip
            if (-not (Test-StrictIpv4 -Value $ip)) { continue }
            if ($seenIps.Add($ip)) { Add-Content -LiteralPath $selectedIpPath -Value $ip -Encoding ASCII; $ctEntryAdded++ }
            Add-Content -LiteralPath $selectedIpCityMapPath -Value "$ip,CT-SEED,ct-pool" -Encoding ASCII
        }
    }

    if ($CandidatePoolMode -eq 'adaptive' -and $seenIps.Count -lt [math]::Max(1, $AdaptiveMinCandidatesPerWorkItem)) {
        Write-Log "Adaptive pool has only $($seenIps.Count) candidates for port $CurrentPort scope $ScopeName; falling back to ip.zip."
        Add-IpZipCandidates
    }
    $ipZipAdded = $script:__cfoptIpZipAdded
    Remove-Variable -Name __cfoptIpZipAdded -Scope Script -ErrorAction SilentlyContinue

    $vps789Added = 0
    foreach ($candidate in $(if ($IncludeVps789Ct) { @($Vps789CtIps) } else { @() })) {
        $ip = [string]$candidate.ip
        if ([string]::IsNullOrWhiteSpace($ip)) {
            continue
        }
        $ip = $ip.Trim()
        if ($seenIps.Add($ip)) {
            Add-Content -LiteralPath $selectedIpPath -Value $ip -Encoding ASCII
            $vps789Added++
        }
        Add-Content -LiteralPath $selectedIpCityMapPath -Value "$ip,VPS789CT,vps789" -Encoding ASCII
    }

    $lineCount = (Get-Content -LiteralPath $selectedIpPath | Where-Object {
        -not [string]::IsNullOrWhiteSpace($_) -and -not $_.TrimStart().StartsWith("#")
    }).Count
    if ($lineCount -eq 0) {
        Write-Log "WARN: Merged IP file is empty for port $CurrentPort. Skipping."
        return $null
    }

    Write-Log "Merged $lineCount IP lines for port $CurrentPort scope $ScopeName mode $CandidatePoolMode into $selectedIpPath. ip.zip added: $ipZipAdded. previous added: $previousAdded. cf-bestip added: $cfBestIpAdded. ip164746 added: $ip164746Added. gslege added: $gslegeAdded. hot-mine added: $hotMineAdded. ct-pool added: $ctEntryAdded. vps789 CT added: $vps789Added."
    return [pscustomobject]@{
        Port = $CurrentPort
        Scope = $ScopeName
        SelectedIpPath = $selectedIpPath
        MapPath = $selectedIpCityMapPath
        CsvPath = $portCsvPath
        StdoutPath = Join-Path $WorkDir "cfst-$CurrentPort-$safeScopeName-stdout.log"
        StderrPath = Join-Path $WorkDir "cfst-$CurrentPort-$safeScopeName-stderr.log"
        StdinPath = Join-Path $WorkDir "cfst-$CurrentPort-$safeScopeName-stdin.txt"
    }
}

function New-PreviousPortWorkItem {
    param(
        [int]$CurrentPort,
        [object[]]$PreviousCsvEntries
    )

    $entries = @($PreviousCsvEntries | Where-Object { $_.Port -eq $CurrentPort })
    if ($entries.Count -eq 0) {
        return $null
    }

    $scopeName = "previous"
    $selectedIpPath = Join-Path $WorkDir "selected-ip-$CurrentPort-$scopeName.txt"
    $selectedIpCityMapPath = Join-Path $WorkDir "selected-ip-city-map-$CurrentPort-$scopeName.csv"
    $portCsvPath = Join-Path $WorkDir "CloudflareSpeedTest-$CurrentPort-$scopeName.csv"
    foreach ($path in @($selectedIpPath, $selectedIpCityMapPath, $portCsvPath)) {
        if (Test-Path -LiteralPath $path) {
            Remove-Item -LiteralPath $path -Force
        }
    }

    $seenIps = [System.Collections.Generic.HashSet[string]]::new([System.StringComparer]::OrdinalIgnoreCase)
    foreach ($entry in $entries) {
        $ip = ([string]$entry.Ip).Trim()
        $city = ([string]$entry.City).Trim()
        if ([string]::IsNullOrWhiteSpace($ip) -or [string]::IsNullOrWhiteSpace($city)) {
            continue
        }
        if ($seenIps.Add($ip)) {
            Add-Content -LiteralPath $selectedIpPath -Value $ip -Encoding ASCII
        }
        Add-Content -LiteralPath $selectedIpCityMapPath -Value "$ip,$city,previous" -Encoding ASCII
    }

    if ($seenIps.Count -eq 0) {
        return $null
    }

    Write-Log "Prepared $($seenIps.Count) previous nodes for full download retest on port $CurrentPort."
    return [pscustomobject]@{
        Port = $CurrentPort
        Scope = $scopeName
        SelectedIpPath = $selectedIpPath
        MapPath = $selectedIpCityMapPath
        CsvPath = $portCsvPath
        StdoutPath = Join-Path $WorkDir "cfst-$CurrentPort-$scopeName-stdout.log"
        StderrPath = Join-Path $WorkDir "cfst-$CurrentPort-$scopeName-stderr.log"
        StdinPath = Join-Path $WorkDir "cfst-$CurrentPort-$scopeName-stdin.txt"
        DownloadTestCount = $seenIps.Count
    }
}

function New-CtEntryPortWorkItem {
    param([int]$CurrentPort, [object[]]$Candidates)
    $entries = @($Candidates | Where-Object { $_.Port -eq $CurrentPort })
    if ($entries.Count -eq 0) { return $null }
    $scopeName = 'ct-entry'
    $selectedIpPath = Join-Path $WorkDir "selected-ip-$CurrentPort-$scopeName.txt"
    $mapPath = Join-Path $WorkDir "selected-ip-city-map-$CurrentPort-$scopeName.csv"
    $csvPathForPort = Join-Path $WorkDir "CloudflareSpeedTest-$CurrentPort-$scopeName.csv"
    foreach ($path in @($selectedIpPath,$mapPath,$csvPathForPort)) { if (Test-Path $path) { Remove-Item $path -Force } }
    $seen = [System.Collections.Generic.HashSet[string]]::new([System.StringComparer]::OrdinalIgnoreCase)
    foreach ($entry in $entries) {
        $ip = [string]$entry.Ip
        if ((Test-StrictIpv4 $ip) -and $seen.Add($ip)) {
            Add-Content $selectedIpPath $ip -Encoding ASCII
            Add-Content $mapPath "$ip,CT-SEED,ct-pool" -Encoding ASCII
        }
    }
    if ($seen.Count -eq 0) { return $null }
    Write-Log "Prepared $($seen.Count) dedicated CT entry candidates for port $CurrentPort."
    return [pscustomobject]@{
        Port=$CurrentPort; Scope=$scopeName; SelectedIpPath=$selectedIpPath; MapPath=$mapPath; CsvPath=$csvPathForPort
        StdoutPath=Join-Path $WorkDir "cfst-$CurrentPort-$scopeName-stdout.log"
        StderrPath=Join-Path $WorkDir "cfst-$CurrentPort-$scopeName-stderr.log"
        StdinPath=Join-Path $WorkDir "cfst-$CurrentPort-$scopeName-stdin.txt"
    }
}

function Get-PositiveTcpPrecheckValue {
    param(
        [int]$Value,
        [int]$Fallback
    )

    if ($Value -gt 0) {
        return $Value
    }
    return $Fallback
}

function Select-TcpPrecheckCandidates {
    param(
        [object[]]$Successful,
        [int]$MaxCandidates
    )

    $groupCounts = @{}
    foreach ($candidate in @($Successful | Sort-Object ElapsedMs, Ordinal)) {
        $groupKey = "$($candidate.City)|$($candidate.Source)"
        $currentCount = if ($groupCounts.ContainsKey($groupKey)) { [int]$groupCounts[$groupKey] } else { 0 }
        if ($currentCount -lt $MaxCandidates) {
            $candidate.Ip
            $groupCounts[$groupKey] = $currentCount + 1
        }
    }
}

function Invoke-TcpPrecheck {
    param(
        [int]$Port,
        [string]$SelectedIpPath,
        [string]$MapPath
    )

    $inputLines = @(Get-Content -LiteralPath $SelectedIpPath | Where-Object {
        -not [string]::IsNullOrWhiteSpace($_) -and -not $_.TrimStart().StartsWith("#")
    })
    if (-not $TcpPrecheckEnabled -or $inputLines.Count -le $TcpPrecheckMinCandidates) {
        return
    }

    $effectiveTimeoutMs = Get-PositiveTcpPrecheckValue -Value $TcpPrecheckTimeoutMs -Fallback 800
    $effectiveThreads = Get-PositiveTcpPrecheckValue -Value $TcpPrecheckThreads -Fallback 128
    $effectiveMaxCandidates = Get-PositiveTcpPrecheckValue -Value $TcpPrecheckMaxCandidates -Fallback 30

    $timer = [System.Diagnostics.Stopwatch]::StartNew()
    try {
        $mapByIp = @{}
        foreach ($line in @(Get-Content -LiteralPath $MapPath)) {
            $fields = $line -split ',', 3
            if ($fields.Count -lt 3) {
                continue
            }
            $ip = $fields[0].Trim()
            $candidate = [pscustomobject]@{ Ip = $ip; City = $fields[1].Trim(); Source = $fields[2].Trim() }
            if (-not $mapByIp.ContainsKey($ip) -or $candidate.Source -eq "previous" -or ($mapByIp[$ip].Source -eq "unknown" -and $candidate.Source -ne "unknown")) {
                $mapByIp[$ip] = $candidate
            }
        }

        $previous = [System.Collections.Generic.List[string]]::new()
        $newCandidates = [System.Collections.Generic.List[object]]::new()
        $ordinal = 0
        foreach ($rawIp in $inputLines) {
            $ip = $rawIp.Trim()
            $mapped = $mapByIp[$ip]
            if ($null -ne $mapped -and $mapped.Source -eq "previous") {
                $previous.Add($ip)
            }
            else {
                if ($null -eq $mapped) {
                    $mapped = [pscustomobject]@{ Ip = $ip; City = "UNKNOWN"; Source = "unknown" }
                }
                $ordinal++
                $mapped | Add-Member -NotePropertyName Ordinal -NotePropertyValue $ordinal -Force
                $newCandidates.Add($mapped)
            }
        }

        $successful = [System.Collections.Generic.List[object]]::new()
        for ($offset = 0; $offset -lt $newCandidates.Count; $offset += $effectiveThreads) {
            $batch = [System.Collections.Generic.List[object]]::new()
            $lastIndex = [Math]::Min($offset + $effectiveThreads - 1, $newCandidates.Count - 1)
            foreach ($index in $offset..$lastIndex) {
                $candidate = $newCandidates[$index]
                $client = [System.Net.Sockets.TcpClient]::new()
                $stopwatch = [System.Diagnostics.Stopwatch]::StartNew()
                try {
                    $asyncResult = $client.BeginConnect($candidate.Ip, $Port, $null, $null)
                    $batch.Add([pscustomobject]@{ Candidate = $candidate; Client = $client; AsyncResult = $asyncResult; Stopwatch = $stopwatch })
                }
                catch {
                    $client.Dispose()
                }
            }

            $pendingItems = [System.Collections.Generic.List[object]]::new()
            foreach ($pending in $batch) {
                $pendingItems.Add($pending)
            }
            while ($pendingItems.Count -gt 0) {
                $madeProgress = $false
                foreach ($pending in @($pendingItems.ToArray())) {
                    $completed = $pending.AsyncResult.IsCompleted
                    $expired = $pending.Stopwatch.ElapsedMilliseconds -ge $effectiveTimeoutMs
                    if (-not $completed -and -not $expired) {
                        continue
                    }
                    try {
                        if ($completed -and $pending.Client.Connected) {
                            $elapsedMs = [int]$pending.Stopwatch.ElapsedMilliseconds
                            $pending.Client.EndConnect($pending.AsyncResult)
                            $successful.Add([pscustomobject]@{
                                Ip = $pending.Candidate.Ip
                                City = $pending.Candidate.City
                                Source = $pending.Candidate.Source
                                ElapsedMs = $elapsedMs
                                Ordinal = $pending.Candidate.Ordinal
                            })
                        }
                    }
                    catch {
                    }
                    finally {
                        $pending.AsyncResult.AsyncWaitHandle.Close()
                        $pending.Client.Dispose()
                        [void]$pendingItems.Remove($pending)
                        $madeProgress = $true
                    }
                }
                if (-not $madeProgress) {
                    Start-Sleep -Milliseconds 1
                }
            }
        }

        $keptNew = @(Select-TcpPrecheckCandidates -Successful $successful.ToArray() -MaxCandidates $effectiveMaxCandidates)

        $result = [System.Collections.Generic.List[string]]::new()
        $seen = [System.Collections.Generic.HashSet[string]]::new([System.StringComparer]::OrdinalIgnoreCase)
        foreach ($ip in @($keptNew) + @($previous)) {
            if ($seen.Add($ip)) {
                $result.Add($ip)
            }
        }
        [System.IO.File]::WriteAllLines($SelectedIpPath, $result, [System.Text.Encoding]::ASCII)
        $timer.Stop()
        Write-Log "TCP precheck input=$($inputLines.Count) connected=$($successful.Count) kept_new=$($keptNew.Count) kept_previous=$($previous.Count) elapsed_ms=$($timer.ElapsedMilliseconds) port=$Port"
    }
    catch {
        Write-Log "WARN: TCP precheck failed; using original candidates."
    }
}

function Get-NonEmptyWorkItems {
    param([object[]]$WorkItems)

    foreach ($item in $WorkItems) {
        $hasCandidates = (Test-Path -LiteralPath $item.SelectedIpPath) -and @(
            Get-Content -LiteralPath $item.SelectedIpPath | Where-Object { -not [string]::IsNullOrWhiteSpace($_) }
        ).Count -gt 0
        if ($hasCandidates) {
            $item
        }
        else {
            Write-Log "WARN: Skipping empty TCP precheck work item port=$($item.Port) scope=$($item.Scope)."
        }
    }
}

function Invoke-ChannelLatencyPool {
    param([object[]]$WorkItems)
    $helper = Join-Path $repoRoot 'scripts\channel_latency_pool.py'
    if (-not (Test-Path -LiteralPath $helper) -or -not (Get-Command $GenericPoolPython -ErrorAction SilentlyContinue)) {
        throw 'Channel latency pool requires Python and scripts/channel_latency_pool.py.'
    }
    $manifest = Join-Path $WorkDir 'channel-latency-work-items.csv'
    $lines = @($WorkItems | ForEach-Object { "$($_.Port),$($_.Scope),$($_.SelectedIpPath),$($_.MapPath)" })
    [System.IO.File]::WriteAllLines($manifest, [string[]]$lines, [System.Text.Encoding]::UTF8)
    $genericPath = Join-Path $WorkDir 'generic-candidates.csv'
    $stderrPath = Join-Path $WorkDir 'channel-latency-stderr.log'
    $latencyUrl = if ($EnableBestCfProbe) { $BestCfIdentityTestUrl } else { $DownloadTestUrl }
    $arguments = Join-ProcessArguments -Arguments @($helper, '--work-items', $manifest, '--generic', $genericPath, '--cfst', $CfstPath, '--workdir', $WorkDir, '--url', $latencyUrl, '--max-latency', ([string]$MaxLatencyMs), '--latency-tests', ([string]$CfstLatencyTestCount), '--top-per-channel-country', ([string]$ChannelLatencyTopPerCountry))
    if ($UseProxyForCfst) { $arguments += ' --use-proxy-for-cfst' }
    $process = Start-Process -FilePath (Get-Command $GenericPoolPython).Source -ArgumentList $arguments -RedirectStandardError $stderrPath -NoNewWindow -Wait -PassThru
    if (Test-Path -LiteralPath $stderrPath) { Get-Content -LiteralPath $stderrPath | ForEach-Object { Write-Log "channel-latency: $_" } }
    if ($process.ExitCode -ne 0) { throw "Channel latency stage exited with code $($process.ExitCode)." }
}

function Invoke-DomainCandidatePool {
    param([int[]]$SelectedPorts)

    if (-not $EnableDomainCandidatePool) {
        Write-Log 'Cloudflare domain candidate source disabled.'
        return @()
    }
    if (-not $EnableBestCfProbe) {
        Write-Log 'WARN: Cloudflare domain candidates require the BestCF probe; skipping domain source.'
        return @()
    }
    $helper = Join-Path $repoRoot 'scripts\domain_candidate_pool.py'
    $pythonCommand = Get-Command $GenericPoolPython -ErrorAction SilentlyContinue
    if (-not (Test-Path -LiteralPath $helper) -or $null -eq $pythonCommand) {
        Write-Log 'WARN: Domain candidate pool requires Python and scripts/domain_candidate_pool.py.'
        return @()
    }
    $manifest = Join-Path $WorkDir 'domain-work-items.csv'
    if (Test-Path -LiteralPath $manifest) { Remove-Item -LiteralPath $manifest -Force }
    $stdoutPath = Join-Path $WorkDir 'domain-candidate-stdout.log'
    $stderrPath = Join-Path $WorkDir 'domain-candidate-stderr.log'
    Write-Log "Fetching and HTTPing Cloudflare domain candidates before IP benchmarks: $DomainCandidateUrl"
    $arguments = Join-ProcessArguments -Arguments @(
        $helper, '--url', $DomainCandidateUrl, '--workdir', $WorkDir,
        '--ports', ($SelectedPorts -join ','), '--top-per-country', ([string]$DomainCandidateTopPerCountry),
        '--max-latency', ([string]$MaxLatencyMs), '--timeout', $DomainCandidateTimeout.ToString('R', [System.Globalization.CultureInfo]::InvariantCulture),
        '--concurrency', ([string]$DomainCandidateConcurrency), '--attempts', ([string]$DomainCandidateAttempts)
    )
    $process = Start-Process -FilePath $pythonCommand.Source -ArgumentList $arguments -RedirectStandardOutput $stdoutPath -RedirectStandardError $stderrPath -NoNewWindow -Wait -PassThru
    if (Test-Path -LiteralPath $stdoutPath) { Get-Content -LiteralPath $stdoutPath | ForEach-Object { Write-Log $_ } }
    if (Test-Path -LiteralPath $stderrPath) { Get-Content -LiteralPath $stderrPath | ForEach-Object { Write-Log "domain-candidate stderr: $_" } }
    if ($process.ExitCode -ne 0 -or -not (Test-Path -LiteralPath $manifest)) {
        Write-Log "WARN: Domain candidate source failed with exit code $($process.ExitCode); continuing with IP sources."
        return @()
    }

    $items = New-Object System.Collections.Generic.List[object]
    foreach ($line in (Get-Content -LiteralPath $manifest | Where-Object { -not [string]::IsNullOrWhiteSpace($_) })) {
        $parts = $line -split ',', 4
        $portValue = 0
        if ($parts.Count -ne 4 -or -not [int]::TryParse($parts[0], [ref]$portValue)) { continue }
        $safeScope = $parts[1] -replace '[^A-Za-z0-9_-]', '_'
        $items.Add([pscustomobject]@{
            Port = $portValue
            Scope = $parts[1]
            SelectedIpPath = $parts[2]
            MapPath = $parts[3]
            CsvPath = Join-Path $WorkDir "CloudflareSpeedTest-$portValue-$safeScope.csv"
            DownloadTestCount = $DomainCandidateTopPerCountry
        }) | Out-Null
    }
    return @($items.ToArray())
}

function Get-CfstArguments {
    param([object]$Item)

    $downloadTestCount = $CfstDownloadTestCount
    $downloadTestTime = $CfstDownloadTestTime
    if ([string]$Item.Scope -like "focus-*") {
        $downloadTestCount = $FocusCfstDownloadTestCount
        $downloadTestTime = $FocusCfstDownloadTestTime
    }
    if ($Item.PSObject.Properties.Name -contains "DownloadTestCount" -and [int]$Item.DownloadTestCount -gt 0) {
        $downloadTestCount = [int]$Item.DownloadTestCount
    }

    $arguments = @(
        "-f", $Item.SelectedIpPath,
        "-o", $Item.CsvPath,
        "-n", ([string]$CfstThreads),
        "-t", ([string]$CfstLatencyTestCount),
        "-tl", ([string]$MaxLatencyMs),
        "-tlr", ($CfstLossRateLimit.ToString("0.##", [System.Globalization.CultureInfo]::InvariantCulture)),
        "-p", "0"
    )
    if ($EnableBestCfProbe) {
        $arguments += "-dd"
    }
    else {
        $arguments += @("-dn", ([string]$downloadTestCount), "-dt", ([string]$downloadTestTime))
    }
    if ($Item.Port -ne 443) {
        $arguments += @("-tp", ([string]$Item.Port))
    }
    if (-not $EnableBestCfProbe -and -not [string]::IsNullOrWhiteSpace($DownloadTestUrl)) {
        $arguments += @("-url", $DownloadTestUrl)
    }
    # In legacy mode CFST keeps extending the download queue when -sl is set.
    # Apply speed policy after merge; BestCF mode owns the download stage.
    if ($CfstEnforceSpeedLimit -and $MinSpeedMbps -gt 0) {
        $arguments += @("-sl", $MinSpeedMbps.ToString("0.##", [System.Globalization.CultureInfo]::InvariantCulture))
    }
    if ($CfstDebug) {
        $arguments += "-debug"
    }
    return $arguments
}

function Initialize-ProbeEndpoint {
    if (-not $EnableBestCfProbe) { return }
    $helper = Join-Path $repoRoot 'scripts\probe_endpoints.py'
    $python = Get-Command $GenericPoolPython -ErrorAction Stop
    $script:probeEndpointProfilePath = Join-Path $WorkDir 'selected-probe-endpoint.json'
    $diagnostics = Join-Path $WorkDir 'probe-endpoint-health.json'
    $registry = $ProbeEndpointRegistry
    if ([string]::IsNullOrWhiteSpace($registry)) { $registry = Join-Path $repoRoot 'config\probe-endpoints.json' }
    $arguments = @($helper, '--registry', $registry, '--provider', $ProbeEndpointProvider,
        '--references', $ProbeEndpointReferences, '--output', $script:probeEndpointProfilePath,
        '--diagnostics', $diagnostics)
    & $python.Source @arguments | ForEach-Object { Write-Log $_ }
    if ($LASTEXITCODE -ne 0) { throw "Probe endpoint health check failed; no full benchmark or upload. See $diagnostics" }
    $profile = Get-Content -LiteralPath $script:probeEndpointProfilePath -Raw -Encoding UTF8 | ConvertFrom-Json
    $script:BestCfIdentityTestUrl = "https://$($profile.host)$($profile.identity_path)"
    $script:DownloadTestUrl = "https://$($profile.host)$($profile.download_path.Replace('{bytes}', '20000000'))"
    Write-Log "Paired probe provider fixed for this run: $($profile.name); identity and download host=$($profile.host)."
}

function Invoke-BestCfProbes {
    param([object[]]$WorkItems)

    if (-not $EnableBestCfProbe) { return }
    $helper = Join-Path $repoRoot 'scripts\bestcf_probe.py'
    $pythonCommand = Get-Command $GenericPoolPython -ErrorAction SilentlyContinue
    if (-not (Test-Path -LiteralPath $helper) -or $null -eq $pythonCommand) {
        throw 'BestCF probing requires Python and scripts/bestcf_probe.py.'
    }
    $diagnosticsPath = Join-Path $WorkDir 'bestcf-probe-diagnostics.csv'
    if (Test-Path -LiteralPath $diagnosticsPath) { Remove-Item -LiteralPath $diagnosticsPath -Force }
    foreach ($item in $WorkItems) {
        if (-not (Test-Path -LiteralPath $item.CsvPath)) { continue }
        $downloadTestCount = if ([string]$item.Scope -like 'focus-*') { $FocusCfstDownloadTestCount } else { $CfstDownloadTestCount }
        $downloadTestTime = if ([string]$item.Scope -like 'focus-*') { $FocusCfstDownloadTestTime } else { $CfstDownloadTestTime }
        if ($item.PSObject.Properties.Name -contains 'DownloadTestCount' -and [int]$item.DownloadTestCount -gt 0) {
            $downloadTestCount = [int]$item.DownloadTestCount
        }
        $stdoutPath = Join-Path $WorkDir "bestcf-$($item.Port)-$($item.Scope)-stdout.log"
        $stderrPath = Join-Path $WorkDir "bestcf-$($item.Port)-$($item.Scope)-stderr.log"
        $arguments = Join-ProcessArguments -Arguments @(
            $helper, '--csv', $item.CsvPath, '--map', $item.MapPath, '--diagnostics', $diagnosticsPath,
            '--port', ([string]$item.Port), '--scope', ([string]$item.Scope), '--limit', ([string]$downloadTestCount),
            '--duration', ([string]$downloadTestTime), '--concurrency', ([string]$BestCfProbeConcurrency),
            '--host-suffix', $BestCfProbeHostSuffix, '--min-speed-mbps', $MinSpeedMbps.ToString('R', [System.Globalization.CultureInfo]::InvariantCulture),
            '--country-speed-floors', $CountryMinSpeedMBPerSec
        )
        if (-not [string]::IsNullOrWhiteSpace($script:probeEndpointProfilePath)) {
            $arguments += ' ' + (Join-ProcessArguments -Arguments @('--endpoint-profile', $script:probeEndpointProfilePath))
        }
        $process = Start-Process -FilePath $pythonCommand.Source -ArgumentList $arguments -RedirectStandardOutput $stdoutPath -RedirectStandardError $stderrPath -NoNewWindow -Wait -PassThru
        if (Test-Path -LiteralPath $stdoutPath) { Get-Content -LiteralPath $stdoutPath | ForEach-Object { Write-Log $_ } }
        if (Test-Path -LiteralPath $stderrPath) { Get-Content -LiteralPath $stderrPath | ForEach-Object { Write-Log "bestcf[$($item.Port)/$($item.Scope)] stderr: $_" } }
        if ($process.ExitCode -ne 0) { throw "BestCF probe exited with code $($process.ExitCode) for port $($item.Port) scope $($item.Scope)." }
    }
}

function Start-CfstProcesses {
    param([object[]]$WorkItems)

    if (-not (Test-Path -LiteralPath $CfstPath)) {
        throw "cfst executable not found: $CfstPath"
    }

    $running = New-Object System.Collections.Generic.List[object]
    $completed = New-Object System.Collections.Generic.List[object]
    foreach ($item in $WorkItems) {
        while ($running.Count -ge $MaxParallelCfst) {
        $finished = @($running.ToArray() | Where-Object { $_.Process.HasExited })
            foreach ($finishedItem in $finished) {
                $completed.Add($finishedItem) | Out-Null
                [void]$running.Remove($finishedItem)
            }
            if ($running.Count -ge $MaxParallelCfst) {
                Start-Sleep -Seconds 2
            }
        }

        foreach ($path in @($item.StdoutPath, $item.StderrPath, $item.StdinPath)) {
            if (Test-Path -LiteralPath $path) {
                Remove-Item -LiteralPath $path -Force
            }
        }
        Set-Content -LiteralPath $item.StdinPath -Value "" -Encoding ASCII

        $cfstArgs = @(Get-CfstArguments -Item $item)

        $argumentText = Join-ProcessArguments -Arguments $cfstArgs
        Write-Log "Starting cfst on port $($item.Port) scope $($item.Scope): $CfstPath $argumentText"
        $proxyEnvNames = @("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "NO_PROXY", "http_proxy", "https_proxy", "all_proxy", "no_proxy")
        $savedProxyEnv = @{}
        if (-not $UseProxyForCfst) {
            foreach ($envName in $proxyEnvNames) {
                $envItem = Get-Item -LiteralPath "Env:$envName" -ErrorAction SilentlyContinue
                if ($null -ne $envItem) {
                    $savedProxyEnv[$envName] = $envItem.Value
                    Remove-Item -LiteralPath "Env:$envName" -ErrorAction SilentlyContinue
                }
            }
        }

        try {
            $process = Start-Process `
                -FilePath $CfstPath `
                -ArgumentList $argumentText `
                -RedirectStandardInput $item.StdinPath `
                -RedirectStandardOutput $item.StdoutPath `
                -RedirectStandardError $item.StderrPath `
                -NoNewWindow `
                -PassThru
        }
        finally {
            if (-not $UseProxyForCfst) {
                foreach ($envName in $proxyEnvNames) {
                    Remove-Item -LiteralPath "Env:$envName" -ErrorAction SilentlyContinue
                }
                foreach ($entry in $savedProxyEnv.GetEnumerator()) {
                    Set-Item -LiteralPath "Env:$($entry.Key)" -Value $entry.Value
                }
            }
        }

        $running.Add([pscustomobject]@{ Item = $item; Process = $process }) | Out-Null
    }

    foreach ($remaining in $running.ToArray()) {
        $completed.Add($remaining) | Out-Null
    }

    return $completed.ToArray()
}

function Wait-CfstProcesses {
    param([object[]]$Running)

    $failed = New-Object System.Collections.Generic.List[string]
    foreach ($entry in $Running) {
        $process = $entry.Process
        $item = $entry.Item
        while (-not $process.HasExited) {
            Start-Sleep -Milliseconds 250
        }

        if (Test-Path -LiteralPath $item.StdoutPath) {
            Get-Content -LiteralPath $item.StdoutPath -Encoding UTF8 | Where-Object { -not [string]::IsNullOrWhiteSpace($_) } | ForEach-Object {
                Write-Log "cfst[$($item.Port)/$($item.Scope)]: $_"
            }
        }
        if (Test-Path -LiteralPath $item.StderrPath) {
            Get-Content -LiteralPath $item.StderrPath -Encoding UTF8 | Where-Object { -not [string]::IsNullOrWhiteSpace($_) } | ForEach-Object {
                Write-Log "cfst[$($item.Port)/$($item.Scope)] stderr: $_"
            }
        }

        if ($null -ne $process.ExitCode -and $process.ExitCode -ne 0) {
            $failed.Add("port $($item.Port) exit code $($process.ExitCode)") | Out-Null
            continue
        }

        if (-not (Test-Path -LiteralPath $item.CsvPath)) {
            Write-Log "WARN: cfst completed but CSV was not created for port $($item.Port) scope $($item.Scope): $($item.CsvPath)"
        }
    }

    if ($failed.Count -gt 0) {
        throw "One or more cfst runs failed: $($failed -join '; ')"
    }
}

function Write-MergedFilteredCsv {
    param(
        [object[]]$WorkItems,
        [System.Collections.Generic.HashSet[string]]$PreviousNodeKeys
    )

    $utf8NoBom = New-Object System.Text.UTF8Encoding($false)
    $cityHeaderName = [string]([char]0x57CE) + [string]([char]0x5E02)
    $portHeaderName = [string]([char]0x7AEF) + [string]([char]0x53E3)
    $ipHeaderName = "IP" + [string]([char]0x5730) + [string]([char]0x5740)
    $coloHeaderName = [string]([char]0x6570) + [string]([char]0x636E) + [string]([char]0x4E2D) + [string]([char]0x5FC3)
    $tlsHeaderName = "TLS"
    $sentHeaderName = [string]([char]0x5DF2) + [string]([char]0x53D1) + [string]([char]0x9001)
    $receivedHeaderName = [string]([char]0x5DF2) + [string]([char]0x63A5) + [string]([char]0x6536)
    $lossHeaderName = [string]([char]0x4E22) + [string]([char]0x5305) + [string]([char]0x7387)
    $latencyHeaderName = [string]([char]0x5E73) + [string]([char]0x5747) + [string]([char]0x5EF6) + [string]([char]0x8FDF)
    $speedHeaderName = [string]([char]0x4E0B) + [string]([char]0x8F7D) + [string]([char]0x901F) + [string]([char]0x5EA6) + "(MB/s)"

    $candidateRows = New-Object System.Collections.Generic.List[object]
    $removed = 0
    $countrySpeedStats = @{}
    foreach ($countryCode in $countryMinSpeedByCode.Keys) {
        $countrySpeedStats[$countryCode] = [pscustomobject]@{
            Evaluated = 0
            Protected = 0
            Removed = 0
            Passed = 0
        }
    }

    foreach ($item in $WorkItems) {
        if (-not (Test-Path -LiteralPath $item.CsvPath)) {
            Write-Log "WARN: Missing cfst CSV for port $($item.Port): $($item.CsvPath). Skipping."
            continue
        }

        $cityByIp = @{}
        $sourceByIp = @{}
        if (Test-Path -LiteralPath $item.MapPath) {
            $mapLines = [System.IO.File]::ReadAllLines($item.MapPath, $utf8NoBom)
            foreach ($mapLine in $mapLines) {
                if ([string]::IsNullOrWhiteSpace($mapLine)) {
                    continue
                }
                $parts = $mapLine -split ",", 3
                if ($parts.Count -ge 2) {
                    $mappedIp = $parts[0]
                    $mappedSource = if ($parts.Count -ge 3 -and -not [string]::IsNullOrWhiteSpace($parts[2])) { $parts[2] } else { "unknown" }
                    $shouldSet = -not $cityByIp.ContainsKey($mappedIp)
                    if (-not $shouldSet -and @("previous", "unknown") -contains $sourceByIp[$mappedIp] -and @("previous", "unknown") -notcontains $mappedSource) {
                        $shouldSet = $true
                    }
                    if ($shouldSet) {
                        $cityByIp[$mappedIp] = $parts[1]
                        $sourceByIp[$mappedIp] = $mappedSource
                    }
                }
            }
        }

        $lines = [System.IO.File]::ReadAllLines($item.CsvPath, $utf8NoBom)
        if ($lines.Count -le 1) {
            Write-Log "WARN: CSV has no data rows for port $($item.Port)."
            continue
        }

        for ($i = 1; $i -lt $lines.Count; $i++) {
            $line = $lines[$i]
            if ([string]::IsNullOrWhiteSpace($line)) {
                continue
            }

            $columns = $line -split ","
            if ($columns.Count -lt 6) {
                $removed++
                continue
            }

            $ip = $columns[0].Trim()
            $received = Convert-ToNumber $columns[2]
            $lossRate = Convert-ToNumber $columns[3]
            $latency = Convert-ToNumber $columns[4]
            $speedText = $columns[5].Trim()
            $speed = 0.0

            if ($null -eq $received -or $null -eq $lossRate -or $null -eq $latency -or $speedText -notmatch '^(?:[0-9]+(?:\.[0-9]+)?|\.[0-9]+)$' -or -not [double]::TryParse($speedText, [System.Globalization.NumberStyles]::Float, [System.Globalization.CultureInfo]::InvariantCulture, [ref]$speed) -or [double]::IsNaN($speed) -or [double]::IsInfinity($speed)) {
                $removed++
                continue
            }

            if ($received -lt $MinReceived -or $lossRate -ne 0 -or $latency -gt $MaxLatencyMs) {
                $removed++
                continue
            }
            $speedMbps = [math]::Round($speed * 8, 2)
            $city = ""
            if ($cityByIp.ContainsKey($ip)) {
                $city = $cityByIp[$ip]
            }
            $dataCenter = if ($columns.Count -gt 6) { $columns[6].Trim() } else { "" }
            $coloCountry = Get-CountryFromColo -Colo $dataCenter
            if (-not [string]::IsNullOrWhiteSpace($coloCountry)) {
                $city = $coloCountry
            }
            if ($city -eq "VPS789CT") {
                if (-not [string]::IsNullOrWhiteSpace($dataCenter) -and $dataCenter -ne "N/A") {
                    $city = $dataCenter
                }
                else {
                    $city = "CT"
                }
            }
            $source = if ($sourceByIp.ContainsKey($ip)) { $sourceByIp[$ip] } else { "unknown" }
            if ($source -like 'generic-*' -and [string]::IsNullOrWhiteSpace($coloCountry)) {
                $removed++
                continue
            }

            $speedMbps = $speedMbps.ToString("0.00", [System.Globalization.CultureInfo]::InvariantCulture)
            $latencyText = [math]::Round($latency, 0).ToString("0", [System.Globalization.CultureInfo]::InvariantCulture)
            $remark = "$city [$($latencyText)ms $($speedMbps)Mbps]"
            $candidateRows.Add([pscustomobject]@{
                Ip = $ip
                Port = [string]$item.Port
                DataCenter = $dataCenter
                City = $remark
                Tls = "true"
                Sent = $columns[1].Trim()
                Received = $columns[2].Trim()
                Loss = $columns[3].Trim()
                Latency = $columns[4].Trim()
                Speed = $columns[5].Trim()
                CityKey = $city
                SpeedNumber = $speed
                LatencyNumber = $latency
                IsPrevious = $PreviousNodeKeys.Contains("$ip|$($item.Port)|$city")
                Source = $source
                IsProtected = $false
                MeetsSpeedPolicy = $false
            })
        }
    }

    $dedupRows = @(
        $candidateRows |
            Group-Object @{ Expression = { "$($_.Ip)|$($_.CityKey)" } } |
            ForEach-Object {
                $_.Group | Sort-Object @{ Expression = "SpeedNumber"; Descending = $true }, @{ Expression = "LatencyNumber"; Descending = $false }, @{ Expression = "Port"; Descending = $false } | Select-Object -First 1
            }
    )

    if ($dedupRows.Count -lt $candidateRows.Count) {
        $removed += ($candidateRows.Count - $dedupRows.Count)
    }

    foreach ($cityGroup in @($dedupRows | Group-Object CityKey)) {
        $city = [string]$cityGroup.Name
        $rankedRows = @($cityGroup.Group | Sort-Object @{ Expression = "SpeedNumber"; Descending = $true }, @{ Expression = "LatencyNumber"; Descending = $false }, @{ Expression = "Ip"; Descending = $false })
        for ($rank = 0; $rank -lt $rankedRows.Count; $rank++) {
            $row = $rankedRows[$rank]
            $speedMbps = $row.SpeedNumber * 8
            if ($speedMbps -lt $MinSpeedMbps) {
                continue
            }
            if ($countryMinSpeedByCode.ContainsKey($city)) {
                $stats = $countrySpeedStats[$city]
                $stats.Evaluated++
                if ($row.SpeedNumber -lt $countryMinSpeedByCode[$city]) {
                    $stats.Removed++
                    continue
                }
                $stats.Passed++
            }
            if ($NearbyPreferredLatencyMs -gt 0 -and $city -in @("HK", "JP") -and $row.LatencyNumber -gt $NearbyPreferredLatencyMs) { continue }
            $row.MeetsSpeedPolicy = $true
        }
    }

    $keptRows = @(
        $dedupRows |
            Group-Object CityKey |
            ForEach-Object {
                $cityName = [string]$_.Name
                $allRowsByLatency = @($_.Group | Sort-Object @{ Expression = "LatencyNumber"; Descending = $false }, @{ Expression = "SpeedNumber"; Descending = $true })
                $sortedGroup = @($allRowsByLatency | Where-Object { $_.MeetsSpeedPolicy })
                $protectedRows = @($sortedGroup | Where-Object { $_.IsProtected } | Sort-Object @{ Expression = "SpeedNumber"; Descending = $true }, @{ Expression = "LatencyNumber"; Descending = $false } | Select-Object -First $MaxPerCity)
                $selectedRows = @($protectedRows)
                $selectedKeys = [System.Collections.Generic.HashSet[string]]::new([System.StringComparer]::OrdinalIgnoreCase)
                foreach ($selected in $selectedRows) {
                    [void]$selectedKeys.Add("$($selected.Ip)|$($selected.Port)|$($selected.CityKey)")
                }
                $remainingGroup = @($sortedGroup | Where-Object { -not $selectedKeys.Contains("$($_.Ip)|$($_.Port)|$($_.CityKey)") })
                $maxPreviousKeep = [math]::Max(0, [math]::Floor($MaxPerCity * (1 - $RollingReplaceFraction)))
                $oldRows = @($remainingGroup | Where-Object { $_.IsPrevious } | Select-Object -First ([math]::Min($maxPreviousKeep, [math]::Max(0, $MaxPerCity - $selectedRows.Count))))
                $newRows = @($remainingGroup | Where-Object { -not $_.IsPrevious } | Select-Object -First ([math]::Max(0, $MaxPerCity - $selectedRows.Count - $oldRows.Count)))
                $selectedRows = @($selectedRows + $oldRows + $newRows)
                foreach ($selected in @($oldRows + $newRows)) {
                    [void]$selectedKeys.Add("$($selected.Ip)|$($selected.Port)|$($selected.CityKey)")
                }
                if ($selectedRows.Count -lt $MaxPerCity) {
                    $fillRows = @(
                        $sortedGroup |
                            Where-Object { -not $selectedKeys.Contains("$($_.Ip)|$($_.Port)|$($_.CityKey)") } |
                            Select-Object -First ($MaxPerCity - $selectedRows.Count)
                    )
                    $selectedRows = @($selectedRows + $fillRows)
                }
                $minimumForCity = [math]::Min($MaxPerCity, [math]::Max(0, $MinNodesPerCountry))
                if ($selectedRows.Count -lt $minimumForCity) {
                    foreach ($selected in $selectedRows) {
                        [void]$selectedKeys.Add("$($selected.Ip)|$($selected.Port)|$($selected.CityKey)")
                    }
                    $fallbackRows = @(
                        $allRowsByLatency |
                            Where-Object { -not $selectedKeys.Contains("$($_.Ip)|$($_.Port)|$($_.CityKey)") } |
                            Select-Object -First ($minimumForCity - $selectedRows.Count)
                    )
                    $selectedRows = @($selectedRows + $fallbackRows)
                    if ($countrySpeedStats.ContainsKey($cityName)) {
                        $countrySpeedStats[$cityName].Protected += $fallbackRows.Count
                    }
                }
                $selectedRows
            } |
            Sort-Object CityKey, @{ Expression = "LatencyNumber"; Descending = $false }, @{ Expression = "SpeedNumber"; Descending = $true }
    )

    if ($keptRows.Count -lt $dedupRows.Count) {
        $removed += ($dedupRows.Count - $keptRows.Count)
    }

    foreach ($countryCode in @($countryMinSpeedByCode.Keys | Sort-Object)) {
        $floor = $countryMinSpeedByCode[$countryCode].ToString("R", [System.Globalization.CultureInfo]::InvariantCulture)
        $stats = $countrySpeedStats[$countryCode]
        Write-Log "Country speed floor $countryCode >= $floor MB/s: evaluated=$($stats.Evaluated) fallback=$($stats.Protected) below=$($stats.Removed) passed=$($stats.Passed)."
    }

    $kept = New-Object System.Collections.Generic.List[string]
    $kept.Add("$ipHeaderName,$portHeaderName,$coloHeaderName,$cityHeaderName,$tlsHeaderName,$sentHeaderName,$receivedHeaderName,$lossHeaderName,$latencyHeaderName,$speedHeaderName")
    $regionCounters = @{}
    foreach ($row in $keptRows) {
        $regionKey = if ([string]::IsNullOrWhiteSpace($row.CityKey)) { "UNK" } else { $row.CityKey }
        if (-not $regionCounters.ContainsKey($regionKey)) {
            $regionCounters[$regionKey] = 0
        }
        $regionCounters[$regionKey]++
        $regionNumber = $regionCounters[$regionKey].ToString("00", [System.Globalization.CultureInfo]::InvariantCulture)
        $speedLabel = $row.SpeedNumber.ToString("0.0", [System.Globalization.CultureInfo]::InvariantCulture)
        $numberedCity = "$regionKey [$TestLocationName#$regionNumber $($speedLabel)MB/s]"
        $kept.Add("$($row.Ip),$($row.Port),$($row.DataCenter),$numberedCity,$($row.Tls),$($row.Sent),$($row.Received),$($row.Loss),$($row.Latency),$($row.Speed)")
    }

    if ($kept.Count -le 1) {
        throw "Filtering removed all CSV rows. Check MaxLatencyMs=$MaxLatencyMs, MinReceived=$MinReceived, and MinSpeedMbps=$MinSpeedMbps. Inspect bestcf-probe-diagnostics.csv for identity/download failures."
    }

    [System.IO.File]::WriteAllLines($csvPath, $kept.ToArray(), (New-Object System.Text.UTF8Encoding($true)))
    Write-Log "Merged and filtered CSV rows across ports. Kept $($kept.Count - 1), removed $removed. Top $MaxPerCity per country/group, minimum $MinNodesPerCountry when enough latency-qualified candidates exist. Rules: received >= $MinReceived, loss = 0, latency <= $MaxLatencyMs ms; speed policy may be bypassed only for minimum-count fallback."
}

function Publish-FileToGitHub {
    param(
        [string]$LocalPath,
        [string]$UploadTargetPath
    )
    $token = Get-GitHubToken
    $encodedPath = ($UploadTargetPath -split "/" | ForEach-Object { [uri]::EscapeDataString($_) }) -join "/"
    $uri = "https://api.github.com/repos/$Owner/$Repo/contents/$encodedPath"
    Write-Log "Reading current GitHub file metadata: $Owner/$Repo/$UploadTargetPath"
    $existingSha = $null
    $metadataPath = Join-Path $WorkDir ("github-metadata-{0}.json" -f [guid]::NewGuid().ToString("N"))
    try {
        $metadataRead = $false
        for ($attempt = 1; $attempt -le 5; $attempt++) {
            Remove-Item -LiteralPath $metadataPath -Force -ErrorAction SilentlyContinue
            $statusCode = & curl.exe `
                --ssl-revoke-best-effort `
                --silent `
                --show-error `
                --location `
                --http1.1 `
                --connect-timeout 20 `
                --max-time 120 `
                --request GET `
                --header "Authorization: Bearer $token" `
                --header "Accept: application/vnd.github+json" `
                --header "X-GitHub-Api-Version: 2022-11-28" `
                --header "User-Agent: CFOptAutoPush" `
                --output $metadataPath `
                --write-out "%{http_code}" `
                "$uri`?ref=$Branch"
            $curlExitCode = $LASTEXITCODE
            $metadataText = if (Test-Path -LiteralPath $metadataPath) { Get-Content -LiteralPath $metadataPath -Raw -Encoding UTF8 } else { "" }
            if ($curlExitCode -eq 0 -and $statusCode -eq "200") {
                $existing = $metadataText | ConvertFrom-Json
                if ([string]::IsNullOrWhiteSpace([string]$existing.sha)) {
                    throw "GitHub metadata response did not contain a file SHA."
                }
                $existingSha = [string]$existing.sha
                $metadataRead = $true
                Write-Log "GitHub file exists. Checking content."
                break
            }
            if ($curlExitCode -eq 0 -and $statusCode -eq "404") {
                $metadataRead = $true
                Write-Log "GitHub file was not found. Upload will create a new file."
                break
            }

            $responseSummary = ($metadataText -replace '\s+', ' ').Trim()
            if ($responseSummary.Length -gt 500) { $responseSummary = $responseSummary.Substring(0, 500) }
            if ($attempt -lt 5) {
                Write-Log "WARN: GitHub metadata attempt $attempt/5 failed: curl=$curlExitCode HTTP=$statusCode response=$responseSummary. Retrying."
                Start-Sleep -Seconds (5 * $attempt)
            }
            else {
                throw "GitHub metadata read failed after 5 attempts: curl=$curlExitCode HTTP=$statusCode response=$responseSummary"
            }
        }
        if (-not $metadataRead) { throw "GitHub metadata read did not complete." }
    }
    finally {
        Remove-Item -LiteralPath $metadataPath -Force -ErrorAction SilentlyContinue
    }

    $bytes = [System.IO.File]::ReadAllBytes($LocalPath)
    $content = [Convert]::ToBase64String($bytes)
    if ($existingSha -and $existing.encoding -eq 'base64' -and ($existing.content -replace '\s', '') -ceq $content) {
        Write-Log "Verified $UploadTargetPath unchanged. Skipping GitHub upload."
        return
    }
    $bodyMap = @{
        message = "Update $UploadTargetPath"
        content = $content
        branch = $Branch
    }
    if (-not [string]::IsNullOrWhiteSpace($existingSha)) {
        $bodyMap.sha = $existingSha
    }
    $body = $bodyMap | ConvertTo-Json -Depth 5
    $bodyPath = Join-Path $WorkDir ("github-upload-{0}.json" -f [guid]::NewGuid().ToString("N"))
    $responsePath = Join-Path $WorkDir ("github-upload-response-{0}.json" -f [guid]::NewGuid().ToString("N"))
    [System.IO.File]::WriteAllText($bodyPath, $body, (New-Object System.Text.UTF8Encoding($false)))

    Write-Log "Uploading $LocalPath to GitHub branch $Branch as $UploadTargetPath."
    try {
        $uploaded = $false
        for ($attempt = 1; $attempt -le 5; $attempt++) {
            Remove-Item -LiteralPath $responsePath -Force -ErrorAction SilentlyContinue
            $statusCode = & curl.exe `
                --ssl-revoke-best-effort `
                --silent `
                --show-error `
                --location `
                --http1.1 `
                --connect-timeout 20 `
                --max-time 180 `
                --request PUT `
                --header "Authorization: Bearer $token" `
                --header "Accept: application/vnd.github+json" `
                --header "X-GitHub-Api-Version: 2022-11-28" `
                --header "User-Agent: CFOptAutoPush" `
                --header "Content-Type: application/json" `
                --data-binary "@$bodyPath" `
                --output $responsePath `
                --write-out "%{http_code}" `
                $uri
            $curlExitCode = $LASTEXITCODE
            $responseText = if (Test-Path -LiteralPath $responsePath) { Get-Content -LiteralPath $responsePath -Raw -Encoding UTF8 } else { "" }
            if ($curlExitCode -eq 0 -and $statusCode -in @("200", "201")) {
                $uploaded = $true
                break
            }
            $responseSummary = ($responseText -replace '\s+', ' ').Trim()
            if ($responseSummary.Length -gt 500) { $responseSummary = $responseSummary.Substring(0, 500) }
            if ($attempt -lt 5) {
                Write-Log "WARN: GitHub upload attempt $attempt/5 failed: curl=$curlExitCode HTTP=$statusCode response=$responseSummary. Retrying."
                Start-Sleep -Seconds (5 * $attempt)
            }
            else {
                throw "GitHub upload failed after 5 attempts: curl=$curlExitCode HTTP=$statusCode response=$responseSummary"
            }
        }
        if (-not $uploaded) { throw "GitHub upload did not complete." }
    }
    finally {
        Remove-Item -LiteralPath $bodyPath -Force -ErrorAction SilentlyContinue
        Remove-Item -LiteralPath $responsePath -Force -ErrorAction SilentlyContinue
    }
}

function Assert-PublicationSafety {
    param([object[]]$PreviousCsvEntries)

    $previous = @($PreviousCsvEntries)
    if ($previous.Count -eq 0) {
        return
    }
    $currentLines = @(
        Get-Content -LiteralPath $csvPath |
            Select-Object -Skip 1 |
            Where-Object { -not [string]::IsNullOrWhiteSpace($_) }
    )
    $minimumTotal = [math]::Ceiling($previous.Count * $MinPublishRetentionRatio)
    if ($currentLines.Count -lt $minimumTotal) {
        throw "Publication safety check blocked upload: current rows $($currentLines.Count) are below $minimumTotal required from $($previous.Count) previous rows."
    }

    Write-Log "Publication safety check passed: current=$($currentLines.Count) previous=$($previous.Count) retention_ratio=$MinPublishRetentionRatio."
}

function Merge-RollingPublicationCsv {
    param([object[]]$PreviousCsvEntries)
    if (-not (Test-Path -LiteralPath $csvPath)) { return }
    $currentCount = @(Get-Content -LiteralPath $csvPath | Select-Object -Skip 1 | Where-Object { -not [string]::IsNullOrWhiteSpace($_) }).Count
    Write-Log "Rolling publication selection kept $currentCount currently qualified nodes; historical rows that failed this run were not restored."
}

function Publish-ToGitHub {
    Publish-FileToGitHub -LocalPath $csvPath -UploadTargetPath $TargetPath
}

function New-ProxyipBestFile {
    if ($DisableProxyipBest) {
        Write-Log "proxyip-best generation disabled."
        return
    }
    if (-not (Test-Path -LiteralPath $ProxyipBestScript)) {
        throw "proxyip-best script not found: $ProxyipBestScript"
    }
    Write-Log "Generating proxyip best list from $ProxyipBestSource"
    & python $ProxyipBestScript --min-entries 10 --source $ProxyipBestSource --output $proxyipBestPath --countries $ProxyipBestCountries --limit $ProxyipBestLimit --country-limits $ProxyipBestCountryLimits --timeout $ProxyipBestTimeout --workers $ProxyipBestWorkers --checker-url $ProxyipBestCheckerUrl --checker-min-response-ratio $ProxyipBestCheckerMinResponseRatio --fallback-source $ProxyipBestFallbackSource --prefilter-timeout $ProxyipBestPrefilterTimeout --prefilter-multiplier $ProxyipBestPrefilterMultiplier
    if ($LASTEXITCODE -ne 0) {
        throw "proxyip-best generation failed with exit code $LASTEXITCODE."
    }
    if (!(Test-Path -LiteralPath $proxyipBestPath) -or (Get-Item -LiteralPath $proxyipBestPath).Length -eq 0) {
        throw "ProxyIP generation returned no entries."
    }
    Write-Log "Generated proxyip best list: $proxyipBestPath"
}

$countryMinSpeedByCode = ConvertFrom-CountryMinSpeedMap `
    -Value $CountryMinSpeedMBPerSec `
    -AllowedCountries $Countries

if ($env:CFOPT_SOURCE_ONLY -ne "1") {
try {
    New-Item -ItemType Directory -Force -Path $WorkDir | Out-Null
    Assert-DirectNetworkPath
    if ($AutoDetectNetworkIsp -or $DetectNetworkIspOnly) {
        $networkDetection = Get-DirectNetworkIsp -FallbackIsp $NetworkIspFallback
        $networkProfile = Resolve-CFOptNetworkProfile `
            -DetectedIsp $networkDetection.Isp `
            -MobileTargetPath $ChinaMobileTargetPath `
            -TelecomTargetPath $ChinaTelecomTargetPath
        $TargetPath = $networkProfile.TargetPath
        if (-not $testLocationNameWasExplicit) {
            $TestLocationName = $networkProfile.TestLocationName
        }
        $stateFile = Join-Path $WorkDir "last-success-$($networkProfile.StateSuffix).txt"
        if ($networkDetection.FallbackUsed) {
            Write-Log "WARN: Direct ISP probes could not identify the carrier; using configured fallback $($networkDetection.Isp). Probe detail: $($networkDetection.DetectionDetail)"
        }
        Write-Log "Direct ISP detected: $($networkDetection.Isp); public_ip=$($networkDetection.PublicIp); recognized_probes=$($networkDetection.RecognizedProbeCount)/$($networkDetection.SuccessfulProbeCount); target=$TargetPath; test_location=$TestLocationName."
        if ($DetectNetworkIspOnly) {
            exit 0
        }
    }
    Write-Log "Starting CFOpt auto push."

    if (-not (Test-IntervalGate)) {
        exit 0
    }

    Initialize-ProbeEndpoint

    if (Test-Path -LiteralPath $extractDir) {
        Remove-Item -LiteralPath $extractDir -Recurse -Force
    }
    New-Item -ItemType Directory -Force -Path $extractDir | Out-Null

    Update-ZipCache

    Write-Log "Extracting $zipPath"
    Expand-Archive -LiteralPath $zipPath -DestinationPath $extractDir -Force

    $effectivePorts = @(Get-EffectivePorts)
    if ($effectivePorts.Count -eq 0) {
        throw "No ports configured."
    }
    Write-Log "Configured ports: $($effectivePorts -join ', ')"

    $domainWorkItems = @(Invoke-DomainCandidatePool -SelectedPorts $effectivePorts)

    $previousCsvEntries = @(Get-PreviousCsvEntries)
    $previousNodeKeys = [System.Collections.Generic.HashSet[string]]::new([System.StringComparer]::OrdinalIgnoreCase)
    foreach ($entry in $previousCsvEntries) {
        [void]$previousNodeKeys.Add("$($entry.Ip)|$($entry.Port)|$($entry.City)")
    }

    $vps789CtIps = @(Get-Vps789CtIps)
    $cfBestIpCandidates = @(Get-CfBestIpCandidates)
    $ip164746Candidates = @(Get-Ip164746Candidates)
    $gslegeCandidates = @(Get-GslegeCloudflareIpCandidates)
    $hotPrefixMiningCandidates = @(Get-HotPrefixMiningCandidates -SeedCandidates @($ip164746Candidates + $gslegeCandidates + $cfBestIpCandidates + $previousCsvEntries))
    Write-Log "Generated $($hotPrefixMiningCandidates.Count) rotating hot-prefix candidates for all available country/port pools."
    $ctEntryPoolCandidates = @(Get-CtEntryPoolCandidates -SelectedPorts $effectivePorts)
    Write-Log "Generated $($ctEntryPoolCandidates.Count) CT entry candidates across $($effectivePorts.Count) configured ports."
    Get-GenericCandidatePool -SelectedPorts $effectivePorts | Out-Null
    $allCountries = @(Get-FocusExcludedCountries)
    $generatedWorkItems = foreach ($effectivePort in $effectivePorts) {
            New-PreviousPortWorkItem -CurrentPort $effectivePort -PreviousCsvEntries $previousCsvEntries
            New-CtEntryPortWorkItem -CurrentPort $effectivePort -Candidates $ctEntryPoolCandidates
            if ($allCountries.Count -gt 0) {
                New-PortWorkItem -CurrentPort $effectivePort -Vps789CtIps $vps789CtIps -CfBestIpCandidates $cfBestIpCandidates -Ip164746Candidates $ip164746Candidates -GslegeCandidates $gslegeCandidates -HotPrefixMiningCandidates $hotPrefixMiningCandidates -PreviousCsvEntries @() -SelectedCountries $allCountries -ScopeName "all" -IncludeVps789Ct $true
            }
            foreach ($focusCountry in @(Get-EffectiveFocusCountries)) {
                if ($Countries -contains $focusCountry) {
                    New-PortWorkItem -CurrentPort $effectivePort -Vps789CtIps @() -CfBestIpCandidates $cfBestIpCandidates -Ip164746Candidates $ip164746Candidates -GslegeCandidates $gslegeCandidates -HotPrefixMiningCandidates $hotPrefixMiningCandidates -PreviousCsvEntries @() -SelectedCountries @($focusCountry) -ScopeName "focus-$focusCountry" -IncludeVps789Ct $false
                }
            }
        }
    $workItems = @($generatedWorkItems | Where-Object { $null -ne $_ })
    if ($workItems.Count -eq 0) {
        throw "No usable port/country inputs were prepared."
    }

    foreach ($item in $workItems) {
        Invoke-TcpPrecheck -Port $item.Port -SelectedIpPath $item.SelectedIpPath -MapPath $item.MapPath
    }
    Invoke-ChannelLatencyPool -WorkItems $workItems
    $workItems = @(Get-NonEmptyWorkItems -WorkItems $workItems)
    if ($workItems.Count -eq 0) {
        throw "No usable port/country inputs remained after TCP precheck."
    }

    if ($DryRun) {
        Write-Log "Dry run enabled. Skipping cfst execution and GitHub upload."
        foreach ($item in $workItems) {
            $dryRunArgs = @(Get-CfstArguments -Item $item)
            Write-Log "Would run: `"$CfstPath`" $(Join-ProcessArguments -Arguments $dryRunArgs)"
        }
        exit 0
    }

    $running = @(Start-CfstProcesses -WorkItems $workItems)
    Wait-CfstProcesses -Running $running
    if ($domainWorkItems.Count -gt 0) {
        $workItems = @($domainWorkItems + $workItems)
        Write-Log "Prepended $($domainWorkItems.Count) domain work items for priority download probing."
    }
    Invoke-BestCfProbes -WorkItems $workItems
    Write-MergedFilteredCsv -WorkItems $workItems -PreviousNodeKeys $previousNodeKeys
    Merge-RollingPublicationCsv -PreviousCsvEntries $previousCsvEntries
    Assert-PublicationSafety -PreviousCsvEntries $previousCsvEntries

    if ($SkipUpload) {
        Write-Log "SkipUpload enabled. CSV generated but GitHub upload and success-state update were skipped."
        exit 0
    }

    Publish-ToGitHub
    (Get-Date).ToString("o") | Set-Content -LiteralPath $stateFile -Encoding ASCII
    Write-Log "CSV publication complete for $Owner/$Repo/$TargetPath."
    if (-not $DisableProxyipBest) {
        New-ProxyipBestFile
        Publish-FileToGitHub -LocalPath $proxyipBestPath -UploadTargetPath $ProxyipBestTargetPath
    }
}
catch {
    Write-Log "ERROR: $($_.Exception.Message)"
    Write-Log "ERROR_DETAIL: $($_.InvocationInfo.PositionMessage)"
    Write-Log "ERROR_STACK: $($_.ScriptStackTrace)"
    throw
}
}
