param(
    [Parameter(Mandatory, ParameterSetName='Launch')][string]$File,
    [Parameter(ParameterSetName='Launch')][hashtable]$Parameters = @{},
    [Parameter(Mandatory, ParameterSetName='Worker')][switch]$Worker
)
$ErrorActionPreference = 'Stop'
if ($Worker) {
    # The parent sends the work only after Windows confirms both limits.
    $line = [Console]::ReadLine()
    if (!$line) { exit 1 }
    $task = $line | ConvertFrom-Json
    $options = @{}
    foreach ($entry in $task.Options.PSObject.Properties) { $options[$entry.Name] = $entry.Value }
    $env:BOROUGH_LIMITED = '1'
    $env:DOTNET_PROCESSOR_COUNT = '3'
    $env:OMP_NUM_THREADS = '2'
    $env:OPENBLAS_NUM_THREADS = '1'
    # Apply only to the editor commandlet and cooker. Unreal keeps at least one shader worker.
    $idle = [Math]::Max(0, [int]$env:NUMBER_OF_PROCESSORS - 1)
    $env:BOROUGH_SHADER_BUDGET = "-ini:Engine:[DevOptions.Shaders]:NumUnusedShaderCompilingThreads=$idle,[DevOptions.Shaders]:NumUnusedShaderCompilingThreadsDuringGame=$idle,[DevOptions.Shaders]:ShaderCompilerCoreCountThreshold=128,[DevOptions.Shaders]:PercentageUnusedShaderCompilingThreads=100"
    $global:LASTEXITCODE = 0
    & $task.Script @options
    exit $LASTEXITCODE
}

if (!('BoroughBackgroundJob' -as [type])) {
    Add-Type -Path (Join-Path $PSScriptRoot 'BackgroundJob.cs')
}
$values = @{}
foreach ($key in $Parameters.Keys) {
    $val = $Parameters[$key]
    if ($val -is [switch]) { $val = $val.IsPresent }
    $values[$key] = $val
}
$task = @{ Script = (Resolve-Path -LiteralPath $File).Path; Options = $values } | ConvertTo-Json -Compress
# Queue work from other terminals so two tasks cannot stack their allowances.
$gate = [Threading.Mutex]::new($false,'Local\BoroughBackgroundQueue')
$ownsGate = $false
$job = $null
$child = $null
try {
    try {
        $ownsGate = $gate.WaitOne(0)
        if (!$ownsGate) {
            Write-Output 'Waiting for the previous Borough background job.'
            while (!$ownsGate) { $ownsGate = $gate.WaitOne(500) }
        }
    }
    catch [Threading.AbandonedMutexException] { $ownsGate = $true }
    $job = [BoroughBackgroundJob]::new()
    $child = [Diagnostics.Process]::new()
    $info = $child.StartInfo
    $info.FileName = (Get-Process -Id $PID).Path
    $info.Arguments = '-NoLogo -NoProfile -NonInteractive -File "' + $PSCommandPath + '" -Worker'
    $info.WorkingDirectory = (Get-Location).Path
    $info.UseShellExecute = $false
    $info.CreateNoWindow = $true
    $info.WindowStyle = 'Hidden'
    $info.RedirectStandardInput = $true
    $info.RedirectStandardOutput = $true
    if (!$child.Start()) { throw 'Could not start the build worker.' }
    $job.Add($child)
    Write-Output $job.Report()
    $child.StandardInput.WriteLine($task)
    $child.StandardInput.Close()
    while ($null -ne ($line = $child.StandardOutput.ReadLine())) { Write-Output $line }
    $child.WaitForExit()
    Write-Output $job.Report()
    $global:LASTEXITCODE = $child.ExitCode
    if ($child.ExitCode -ne 0) { throw "Limited build failed with exit code $($child.ExitCode)." }
}
finally {
    if ($child) { $child.Dispose() }
    if ($job) { $job.Dispose() }
    if ($ownsGate) { $gate.ReleaseMutex() }
    $gate.Dispose()
}
