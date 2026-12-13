param([switch]$Test,[switch]$Preview,[switch]$Release,[string]$CoffeeQr)
$ErrorActionPreference='Stop'
$compiler=Join-Path $env:WINDIR 'Microsoft.NET\Framework\v4.0.30319\csc.exe'
$refs=@('/r:System.Windows.Forms.dll','/r:System.Drawing.dll','/r:System.Web.Extensions.dll','/r:System.IO.Compression.dll','/r:System.IO.Compression.FileSystem.dll')
$art=Join-Path $PSScriptRoot 'art'
[void][IO.Directory]::CreateDirectory($art)
Add-Type -AssemblyName System.Drawing
function Export-LauncherArt([string]$atlas,[string]$id,[int]$x,[int]$y,[int]$w,[int]$h) {
    $inputFile=Join-Path $PSScriptRoot "..\$atlas.png"
    if(!(Test-Path -LiteralPath $inputFile)){ $inputFile=Join-Path $PSScriptRoot "$atlas.png" }
    $source=[Drawing.Bitmap]::FromFile($inputFile)
    try {
        $bmp=$source.Clone([Drawing.Rectangle]::new($x,$y,$w,$h),[Drawing.Imaging.PixelFormat]::Format24bppRgb)
        try { $bmp.Save((Join-Path $art "$id.png"),[Drawing.Imaging.ImageFormat]::Png) } finally { $bmp.Dispose() }
    }finally{ $source.Dispose() }
}
# Original illustrations made for Rework. The launcher needs no game data to start.
Export-LauncherArt legend_machine_atlas sun 3 564 694 552
Export-LauncherArt legend_machine_atlas moon 705 564 693 552
Export-LauncherArt legend_machine_atlas iron 3 3 694 553
Export-LauncherArt dominion_atlas tavern 4 647 400 314
Export-LauncherArt dominion_atlas crown 3 3 400 315
Export-LauncherArt dominion_atlas team 411 3 400 315
Export-LauncherArt dominion_atlas guards 819 3 400 315
Export-LauncherArt dominion_atlas shop 1227 326 399 312
Export-LauncherArt dominion_atlas medal 1227 3 399 315
Export-LauncherArt dominion_atlas study 411 647 400 314
$inputs=@("$PSScriptRoot\UpdateLauncher.cs","$PSScriptRoot\HangarLogic.cs","$PSScriptRoot\Hangar.cs")
$assets=@('sun','moon','iron','tavern','crown','team','guards','shop','medal','study') | ForEach-Object {"/resource:$art\$_.png,$_.png"}
$options=@('/nologo','/platform:x86','/optimize+','/codepage:65001')
if($Release){$options+='/define:REWORK_RELEASE'}
$qrTemp=$null
try {
if($CoffeeQr){
 $qrTemp=[IO.Path]::GetTempFileName()
 $qrArgs=@('run','--offline','--with','pillow==13.0.0','--with','zxing-cpp==3.2.2','python','-X','utf8',"$PSScriptRoot\coffee_qr.py",(Resolve-Path -LiteralPath $CoffeeQr).Path)
 & uv @qrArgs $qrTemp
 if($LASTEXITCODE -ne 0){throw 'Coffee QR validation failed.'}
 $assets+="/resource:$qrTemp,coffee.qr"
 $options+='/define:COFFEE_QR'
}
if($Test -or $Preview){
 & $compiler @options /target:exe /main:UpdaterTests "/out:$PSScriptRoot\UpdaterTests.exe" @refs @assets @inputs "$PSScriptRoot\UpdaterTests.cs" "$PSScriptRoot\HangarTests.cs"
 if($LASTEXITCODE -ne 0){throw 'Updater test build failed.'}
 & "$PSScriptRoot\UpdaterTests.exe" --ui
 if($LASTEXITCODE -ne 0){throw 'Interface checks failed.'}
 if($CoffeeQr){
  & uv @qrArgs --verify
  if($LASTEXITCODE -ne 0){throw 'Coffee QR render check failed.'}
 }
 if($Test){
  & "$PSScriptRoot\UpdaterTests.exe"
  if($LASTEXITCODE -ne 0){throw 'Updater tests failed.'}
 }
}
& $compiler @options /target:exe /r:System.Drawing.dll "/out:$art\LauncherIcon.exe" "$PSScriptRoot\LauncherIcon.cs"
if($LASTEXITCODE -ne 0){throw 'Icon build failed.'}
& "$art\LauncherIcon.exe" "$art\Rework.ico"
if($LASTEXITCODE -ne 0){throw 'Icon generation failed.'}
& $compiler @options /target:winexe "/win32icon:$art\Rework.ico" "/out:$PSScriptRoot\SteelReworkLauncher.exe" @refs @assets @inputs
if($LASTEXITCODE -ne 0){throw 'Launcher build failed.'}
}finally{
 if($qrTemp){Remove-Item -LiteralPath $qrTemp -Force}
}
