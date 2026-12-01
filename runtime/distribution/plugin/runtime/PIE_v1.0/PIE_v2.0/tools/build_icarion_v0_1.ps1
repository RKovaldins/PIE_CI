param(
    [string]$SourceRoot = "",
    [string]$BuildRoot = "",
    [string]$InstallRoot = "",
    [string]$Generator = "",
    [string]$CMakePath = "",
    [string]$VcpkgRoot = "",
    [string]$VcpkgInstalledRoot = ""
)
$ErrorActionPreference = "Stop"
$v2 = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot "..")).Path
if (-not $SourceRoot) { $SourceRoot = Join-Path $v2 "external_sources\analytical_virtual_validation\ICARION-6cdf5a8173398f2904f084492facb9ae905eb3ab" }
if (-not $BuildRoot) { $BuildRoot = Join-Path $v2 "runs\icarion_build_v0_1\build-ninja-msvc-sdk2" }
if (-not $InstallRoot) { $InstallRoot = Join-Path $v2 "runs\icarion_build_v0_1\install" }
if (-not $VcpkgInstalledRoot) { $VcpkgInstalledRoot = Join-Path $v2 "runs\icarion_build_v0_1\vcpkg_installed" }
$visualStudioRoot = "C:\Program Files\Microsoft Visual Studio\18\Professional"
if (-not $CMakePath) {
    $pathCMake = Get-Command cmake -ErrorAction SilentlyContinue
    if ($pathCMake) {
        $CMakePath = $pathCMake.Source
    } else {
        $bundledCMake = Join-Path $visualStudioRoot "Common7\IDE\CommonExtensions\Microsoft\CMake\CMake\bin\cmake.exe"
        if (Test-Path -LiteralPath $bundledCMake -PathType Leaf) { $CMakePath = $bundledCMake }
    }
}
if (-not $VcpkgRoot) {
    $bundledVcpkg = Join-Path $visualStudioRoot "VC\vcpkg"
    if (Test-Path -LiteralPath $bundledVcpkg -PathType Container) { $VcpkgRoot = $bundledVcpkg }
}
if (-not $Generator -and (Test-Path -LiteralPath $visualStudioRoot -PathType Container)) {
    $Generator = "Ninja"
}
$vcvars = Join-Path $visualStudioRoot "VC\Auxiliary\Build\vcvars64.bat"
$ninja = Join-Path $visualStudioRoot "Common7\IDE\CommonExtensions\Microsoft\CMake\Ninja\ninja.exe"
$compiler = Join-Path $visualStudioRoot "VC\Tools\MSVC\14.51.36231\bin\Hostx64\x64\cl.exe"
$sdkBin = "C:\Program Files (x86)\Windows Kits\10\bin\10.0.26100.0\x64"
$resourceCompiler = Join-Path $sdkBin "rc.exe"
$manifestTool = Join-Path $sdkBin "mt.exe"
$compilerCMake = $compiler.Replace('\', '/')
$resourceCompilerCMake = $resourceCompiler.Replace('\', '/')
$manifestToolCMake = $manifestTool.Replace('\', '/')
if (Test-Path -LiteralPath $vcvars -PathType Leaf) {
    $environmentLines = & cmd.exe /s /c "`"$vcvars`" >nul && set"
    foreach ($line in $environmentLines) {
        $separator = $line.IndexOf('=')
        if ($separator -gt 0) {
            [Environment]::SetEnvironmentVariable($line.Substring(0, $separator), $line.Substring($separator + 1), 'Process')
        }
    }
}
$receiptPath = Join-Path (Split-Path $BuildRoot -Parent) "BUILD_RECEIPT_v0_1.json"
New-Item -ItemType Directory -Force -Path (Split-Path $receiptPath -Parent) | Out-Null

$missing = @()
if (-not $CMakePath -or -not (Test-Path -LiteralPath $CMakePath -PathType Leaf)) { $missing += "cmake>=3.16" }
if (-not (Test-Path -LiteralPath $SourceRoot -PathType Container)) { $missing += "pinned ICARION source" }
if (-not (Test-Path -LiteralPath $vcvars -PathType Leaf)) { $missing += "Visual Studio vcvars64 compiler environment" }
if (-not (Test-Path -LiteralPath $compiler -PathType Leaf)) { $missing += "Visual Studio x64 C/C++ compiler" }
if (-not (Test-Path -LiteralPath $resourceCompiler -PathType Leaf)) { $missing += "Windows SDK resource compiler" }
if (-not (Test-Path -LiteralPath $manifestTool -PathType Leaf)) { $missing += "Windows SDK manifest tool" }
if ($Generator -eq "Ninja" -and -not (Test-Path -LiteralPath $ninja -PathType Leaf)) { $missing += "Visual Studio bundled Ninja" }
$toolchain = if ($VcpkgRoot) { Join-Path $VcpkgRoot "scripts\buildsystems\vcpkg.cmake" } else { "" }
if (-not $toolchain -or -not (Test-Path -LiteralPath $toolchain -PathType Leaf)) { $missing += "vcpkg CMake toolchain" }
if (-not (Test-Path -LiteralPath (Join-Path $VcpkgInstalledRoot "x64-windows") -PathType Container)) { $missing += "installed x64-windows dependency tree" }
if ($missing.Count -gt 0) {
    [ordered]@{
        schema = "icarion-build-receipt-v0.1"
        status = "UNAVAILABLE"
        source_root = $SourceRoot
        build_root = $BuildRoot
        install_root = $InstallRoot
        residue = $missing
    } | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath $receiptPath -Encoding utf8
    Get-Content -LiteralPath $receiptPath
    exit 2
}

$configure = @(
    "-S", $SourceRoot,
    "-B", $BuildRoot,
    "-DCMAKE_BUILD_TYPE=Release",
    "-DICARION_BUILD_TESTS=OFF",
    "-DUSE_GPU_ACCEL=OFF",
    "-DCMAKE_INSTALL_PREFIX=$InstallRoot",
    "-DCMAKE_TOOLCHAIN_FILE=$toolchain",
    "-DVCPKG_INSTALLED_DIR=$VcpkgInstalledRoot",
    "-DVCPKG_TARGET_TRIPLET=x64-windows",
    "-DCMAKE_C_COMPILER=$compilerCMake",
    "-DCMAKE_CXX_COMPILER=$compilerCMake",
    "-DCMAKE_RC_COMPILER=$resourceCompilerCMake",
    "-DCMAKE_MT=$manifestToolCMake"
)
if ($Generator) { $configure += @("-G", $Generator) }
if ($Generator -eq "Ninja") { $configure += "-DCMAKE_MAKE_PROGRAM=$ninja" }
& $CMakePath @configure
if ($LASTEXITCODE -ne 0) { throw "ICARION CMake configuration failed" }
& $CMakePath --build $BuildRoot --config Release --parallel
if ($LASTEXITCODE -ne 0) { throw "ICARION build failed" }
& $CMakePath --install $BuildRoot --config Release
if ($LASTEXITCODE -ne 0) { throw "ICARION install failed" }

$binary = Get-ChildItem -LiteralPath $InstallRoot -Recurse -File -Filter "icarion_main*" | Select-Object -First 1
[ordered]@{
    schema = "icarion-build-receipt-v0.1"
    status = $(if ($binary) { "COMPLETE" } else { "FAILED" })
    source_root = (Resolve-Path -LiteralPath $SourceRoot).Path
    source_commit = "6cdf5a8173398f2904f084492facb9ae905eb3ab"
    build_root = (Resolve-Path -LiteralPath $BuildRoot).Path
    install_root = (Resolve-Path -LiteralPath $InstallRoot).Path
    cmake = (Resolve-Path -LiteralPath $CMakePath).Path
    generator = $Generator
    vcpkg_toolchain = (Resolve-Path -LiteralPath $toolchain).Path
    vcpkg_installed_root = (Resolve-Path -LiteralPath $VcpkgInstalledRoot).Path
    executable = $(if ($binary) { $binary.FullName } else { $null })
    executable_sha256 = $(if ($binary) { (Get-FileHash -LiteralPath $binary.FullName -Algorithm SHA256).Hash.ToLowerInvariant() } else { $null })
    residue = $(if ($binary) { @() } else { @("install completed without locating icarion_main") })
} | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath $receiptPath -Encoding utf8
Get-Content -LiteralPath $receiptPath
if (-not $binary) { exit 3 }
