# Run on your own Windows PC with GitHub CLI (gh) and a Java JDK (keytool).
# Generates or reuses a local encrypted PKCS12 key; sends secrets to GitHub over gh.
# Do NOT commit the keystore or disclose the password.
param([Parameter(Mandatory=$true)][ValidatePattern('^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$')][string]$Repository)
$ErrorActionPreference = 'Stop'
$repo = $Repository
function Set-RepoSecret([string]$name, [string]$value) {
    $psi = New-Object System.Diagnostics.ProcessStartInfo
    $psi.FileName = (Get-Command gh -CommandType Application).Source
    $psi.Arguments = "secret set $name --repo $repo"
    $psi.UseShellExecute = $false
    $psi.RedirectStandardInput = $true
    $proc = [System.Diagnostics.Process]::Start($psi)
    try {
        $proc.StandardInput.Write($value)
        $proc.StandardInput.Close()
        $proc.WaitForExit()
        if ($proc.ExitCode -ne 0) { throw "GitHub-Secret $name konnte nicht gespeichert werden." }
    } finally { $proc.Dispose() }
}
if (!(Get-Command gh -ErrorAction SilentlyContinue) -or !(Get-Command keytool -ErrorAction SilentlyContinue)) {
    throw 'Installiere zuerst GitHub CLI (gh) und ein Java JDK (keytool).'
}
gh auth status
if ($LASTEXITCODE -ne 0) { throw 'Bitte zuerst gh auth login ausfuehren.' }
$secretList = gh secret list --repo $repo --json name
if ($LASTEXITCODE -ne 0) { throw 'Kein Zugriff auf die GitHub-Secrets dieses Repositorys.' }
$names = ($secretList | ConvertFrom-Json).name
if ($names -contains 'ANDROID_KEYSTORE_B64' -and $names -contains 'ANDROID_KEYSTORE_PASSWORD') {
    throw 'Beide Signatur-Secrets existieren bereits. Nicht ersetzen, sonst sind Updates unmoeglich.'
}
$directory = Join-Path $env:LOCALAPPDATA 'Live-Ausschnitt-Signing'
$keystore = Join-Path $directory 'live.p12'
if (($names -contains 'ANDROID_KEYSTORE_B64' -or $names -contains 'ANDROID_KEYSTORE_PASSWORD') -and !(Test-Path $keystore)) {
    throw 'Ein Signatur-Secret existiert bereits. Zuerst den urspruenglichen Schluessel wiederherstellen.'
}
New-Item -ItemType Directory -Force $directory | Out-Null
Write-Host 'Waehle ein sicheres Passwort (mindestens 12 Zeichen) und sichere es zusammen mit der Schluesseldatei.'
$secure = Read-Host 'Passwort des APK-Signaturschluessels' -AsSecureString
$ptr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure)
try {
    $env:LIVE_APK_PASSWORD = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($ptr)
    if ($env:LIVE_APK_PASSWORD -notmatch '^[!-~]{12,}$') { throw 'Mindestens 12 druckbare ASCII-Zeichen, keine Leerzeichen.' }
    if (!(Test-Path $keystore)) {
        & keytool -genkeypair -storetype PKCS12 -keystore $keystore -alias live -keyalg RSA -keysize 3072 -validity 10000 -dname 'CN=Live-Ausschnitt' -storepass:env LIVE_APK_PASSWORD -keypass:env LIVE_APK_PASSWORD
        if ($LASTEXITCODE -ne 0) { throw 'Schluesselerstellung fehlgeschlagen.' }
    }
    & keytool -list -keystore $keystore -alias live -storepass:env LIVE_APK_PASSWORD | Out-Null
    if ($LASTEXITCODE -ne 0) { throw 'Passwort oder Schluessel ungueltig.' }
    Set-RepoSecret 'ANDROID_KEYSTORE_B64' ([Convert]::ToBase64String([IO.File]::ReadAllBytes($keystore)))
    Set-RepoSecret 'ANDROID_KEYSTORE_PASSWORD' $env:LIVE_APK_PASSWORD
    Write-Host "Signatur eingerichtet. Schluesseldatei sicher aufbewahren: $keystore"
    Write-Host 'Den Windows + Android Workflow danach erneut starten. Bisherige temporaer signierte Beta einmalig deinstallieren.'
} finally {
    Remove-Item Env:LIVE_APK_PASSWORD -ErrorAction SilentlyContinue
    [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($ptr)
}
