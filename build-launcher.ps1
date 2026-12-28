param([switch]$Test,[switch]$Preview,[switch]$Release,[string]$CoffeeQr,[string]$KeepLocalQr,[string]$ShippedQr)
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
$inputs=@("$PSScriptRoot\UpdateLauncher.cs","$PSScriptRoot\HangarLogic.cs","$PSScriptRoot\Hangar.cs","$PSScriptRoot\hd\HDUpgrade.cs")
$assets=@('sun','moon','iron','tavern','crown','team','guards','shop','medal','study') | ForEach-Object {"/resource:$art\$_.png,$_.png"}
$options=@('/nologo','/platform:x86','/optimize+','/codepage:65001')
if($Release){$options+='/define:REWORK_RELEASE'}
$qrTemp=$null
try {
if($KeepLocalQr){
 if($CoffeeQr -or $Release){throw "Local resource reuse is for development builds only"}
 $trustedLaunchers=@(
  'E13CD4504CEA60F4A12C8DF234FCE311B9CFF2FF1E6A26F15BD931A49A2CF1AB'
  'DD447678A74724AD5270622F9B9148ED9B9D333A9672A200F491C82D151BB8F6'
 )
 if((Get-FileHash -LiteralPath $KeepLocalQr).Hash -notin $trustedLaunchers){throw 'Expected a verified local 0.32.1 or 0.33.0 launcher'}
 $qrTemp=[IO.Path]::GetTempFileName()
 $env:REWORK_SOURCE=$KeepLocalQr
 $env:REWORK_TEMP=$qrTemp
 & "$env:WINDIR\SysWOW64\WindowsPowerShell\v1.0\powershell.exe" -NoProfile -Command {
  $ErrorActionPreference='Stop'
  $source=[Reflection.Assembly]::Load([IO.File]::ReadAllBytes($env:REWORK_SOURCE))
  $stream=$source.GetManifestResourceStream('coffee.qr')
  if(!$stream){throw 'Existing resource not found'}
  $file=[IO.File]::Create($env:REWORK_TEMP)
  try{$stream.CopyTo($file)}finally{$file.Dispose();$stream.Dispose()}
 }
 if($LASTEXITCODE -ne 0 -or !(Get-Item $qrTemp).Length){throw "Resource transfer failed"}
 $assets+="/resource:$qrTemp,coffee.qr"
 $options+='/define:COFFEE_QR'
}
if($ShippedQr){
 # The module grid already published in v0.43.0, byte for byte. No image reader needed.
 if((Get-FileHash -LiteralPath $ShippedQr).Hash -ne '73E9842A29F586416A109EA175271DEE32B75C3E23A194BAA580C16532BE3111'){throw 'This is not the published QR.'}
 $qrTemp=[IO.Path]::GetTempFileName()
 Copy-Item -LiteralPath $ShippedQr -Destination $qrTemp -Force
 $assets+="/resource:$qrTemp,coffee.qr"
 $options+='/define:COFFEE_QR'
}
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
