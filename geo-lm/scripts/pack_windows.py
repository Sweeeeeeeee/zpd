"""Wrap the portable training ZIP in a self-extracting Windows launcher."""

import argparse
import base64
import hashlib
import io
from pathlib import Path
import tempfile
import zipfile


RUNS = Path(__file__).resolve().parents[1] / "runs"

BATCH = r'''@echo off
setlocal EnableExtensions DisableDelayedExpansion
set "ZPD_WRAPPER=%~f0"
set "ZPD_KIT=%~dp0ZPD-OVERNIGHT\kit-@VERSION@"
set "ZPD_DIGEST=@DIGEST@"
if exist "%ZPD_KIT%\.ready-%ZPD_DIGEST%" if exist "%ZPD_KIT%\START-WINDOWS.cmd" goto :launch
echo Extracting the training kit beside this file...
"%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" -NoLogo -NoProfile -NonInteractive -Command "$ErrorActionPreference = 'Stop'; $parts = [regex]::Split([IO.File]::ReadAllText($env:ZPD_WRAPPER), '(?m)^:__ZPD_(?:PS|ZIP)__\r?$'); & ([scriptblock]::Create($parts[1])) $parts[2]" || goto :failed
if not exist "%ZPD_KIT%\.ready-%ZPD_DIGEST%" goto :failed
if not exist "%ZPD_KIT%\START-WINDOWS.cmd" goto :failed
:launch
pushd "%ZPD_KIT%" || goto :failed
call .\START-WINDOWS.cmd
set "ZPD_RESULT=%errorlevel%"
popd
exit /b %ZPD_RESULT%
:failed
echo Could not open the training kit. Check the message above and try this file again.
pause
exit /b 1
'''

EXTRACT = r'''param([string]$encoded)

$target = $env:ZPD_KIT
$marker = '.ready-' + $env:ZPD_DIGEST
$starter = 'START-WINDOWS.cmd'

function Test-Ready {
    [IO.File]::Exists([IO.Path]::Combine($target, $marker)) -and
        [IO.File]::Exists([IO.Path]::Combine($target, $starter))
}

if ([IO.Directory]::Exists($target)) {
    if (Test-Ready) { return }
    throw "The kit folder is incomplete. Move it aside to preserve any existing files and retry. $target"
}

$payload = [Convert]::FromBase64String($encoded)
$sha256 = [Security.Cryptography.SHA256]::Create()
try {
    $digest = [BitConverter]::ToString($sha256.ComputeHash($payload)).Replace('-', '')
} finally {
    $sha256.Dispose()
}
if ($digest -ne $env:ZPD_DIGEST) { throw 'The downloaded kit is damaged. Download the CMD file again.' }

Add-Type -AssemblyName System.IO.Compression
Add-Type -AssemblyName System.IO.Compression.FileSystem
$root = [IO.Path]::GetDirectoryName($target)
$staging = [IO.Path]::Combine($root, '.extract-' + [Guid]::NewGuid().ToString('N'))
[void][IO.Directory]::CreateDirectory($staging)
try {
    $stream = [IO.MemoryStream]::new($payload)
    try {
        $archive = [IO.Compression.ZipArchive]::new($stream, [IO.Compression.ZipArchiveMode]::Read)
        try {
            [IO.Compression.ZipFileExtensions]::ExtractToDirectory($archive, $staging)
        } finally {
            $archive.Dispose()
        }
    } finally {
        $stream.Dispose()
    }
    if (-not [IO.File]::Exists([IO.Path]::Combine($staging, $starter))) {
        throw 'The embedded kit has no Windows launcher.'
    }
    [IO.File]::WriteAllText([IO.Path]::Combine($staging, $marker), $env:ZPD_DIGEST)

    # Publish only a complete kit. A simultaneous launch may already have published it.
    try {
        [IO.Directory]::Move($staging, $target)
    } catch [IO.IOException] {
        if (-not (Test-Ready)) { throw }
    }
} finally {
    if ([IO.Directory]::Exists($staging)) { [IO.Directory]::Delete($staging, $true) }
}
'''


def pack(source, output):
    if output.suffix.lower() != ".cmd":
        raise ValueError("The Windows launcher must use the .cmd extension.")
    payload = source.read_bytes()
    with zipfile.ZipFile(io.BytesIO(payload)) as archive:
        if "START-WINDOWS.cmd" not in archive.namelist():
            raise ValueError("The portable ZIP must include START-WINDOWS.cmd at its root.")

    digest = hashlib.sha256(payload).hexdigest()
    batch = BATCH.replace("@DIGEST@", digest).replace("@VERSION@", digest[:16])
    script = (batch + ":__ZPD_PS__\n" + EXTRACT + ":__ZPD_ZIP__\n").encode("ascii")
    launcher = (script + base64.encodebytes(payload)).replace(b"\n", b"\r\n")
    if not output.is_file() or output.read_bytes() != launcher:
        output.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=output.parent) as work:
            staged = Path(work) / "launcher.cmd"
            staged.write_bytes(launcher)
            staged.replace(output)
    print(f"{output} ({len(launcher) / 2**20:.1f} MiB, SHA-256 {hashlib.sha256(launcher).hexdigest()})")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--zip", type=Path, default=RUNS / "zpd-apmaciba.zip")
    parser.add_argument("--output", type=Path, default=RUNS / "ZPD-OVERNIGHT.cmd")
    args = parser.parse_args()
    try:
        pack(args.zip, args.output)
    except (OSError, ValueError, zipfile.BadZipFile) as exc:
        parser.exit(1, f"{exc}\n")


if __name__ == "__main__":
    main()
