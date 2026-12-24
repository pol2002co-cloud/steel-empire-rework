param([string]$GamePath)
$ErrorActionPreference='Stop'
Import-Module (Join-Path $PSHOME 'Modules\Microsoft.PowerShell.Utility\Microsoft.PowerShell.Utility.psd1') -Force
if([string]::IsNullOrWhiteSpace($GamePath)){
 Add-Type -AssemblyName System.Windows.Forms
 $dialog=New-Object System.Windows.Forms.FolderBrowserDialog
 $dialog.Description='Select your original Steel Empire game folder.'
 $dialog.ShowNewFolderButton=$false
 try {if($dialog.ShowDialog() -ne [System.Windows.Forms.DialogResult]::OK){exit 0};$GamePath=$dialog.SelectedPath}finally{$dialog.Dispose()}
}
$g=(Resolve-Path -LiteralPath $GamePath).Path.TrimEnd('\')
function Check-File($path,$expected){
 if((Get-FileHash -LiteralPath $path).Hash -ne $expected){throw "Damaged or unexpected file: $path"}
}
# Check the art files before the patch changes anything.
$art=Join-Path $PSScriptRoot 'hd\art.bin';$delta=Join-Path $PSScriptRoot 'hd\SteelArt035.delta'
Write-Output 'Checking HD art...'
Check-File $art '6cc38cab884f6ad9bcf9ea062367536b487249479c372babca64fab467c65b21'
Check-File $delta 'e0cb94f749e2a07421d516c0b6a24d7eafc5cab6040184e0c699dcd5a77e346b'
if((New-Object IO.DriveInfo ([IO.Path]::GetPathRoot($g))).AvailableFreeSpace -lt 1GB){throw 'At least 1 GB of free space is required. No files changed.'}
& (Join-Path $PSScriptRoot 'Install-Patch.ps1') -GamePath $g
$dest=Join-Path $g 'SteelArt.hdp'
$hash='0111b72837929af106257725df3a5c2a07dbeef8ee17d15cd5d9c9bd6cfed79c'
if((Test-Path -LiteralPath $dest) -and (Get-FileHash -LiteralPath $dest).Hash -eq $hash){Write-Output 'HD art is already installed.';return}
Write-Output 'Building HD art. This takes a few minutes...'
Add-Type -Path (Join-Path $PSScriptRoot 'hd\HD321.cs'),(Join-Path $PSScriptRoot 'hd\HDUpgrade.cs'),(Join-Path $PSScriptRoot 'hd\HDInstall.cs')
$id=[guid]::NewGuid().ToString('N')
$base="$dest.$id.base.tmp";$tmp="$dest.$id.tmp"
try{
 [HD321]::Build($g,$art,$base)
 Check-File $base '75e6775d7fc0708bb6e1e853540927baa54a98613fa24c80e882276a8d065870'
 [HDInstall]::Upgrade($base,$delta,$tmp,(Join-Path $g 'patch104.pak'))
 Check-File $tmp $hash
 if(Test-Path -LiteralPath $dest){[IO.File]::Replace($tmp,$dest,"$dest.$id.bak")}
 else{[IO.File]::Move($tmp,$dest)}
 Write-Output 'HD art installed. Run SteelReworkLauncher.exe to play.'
}finally{foreach($f in $base,$tmp){if(Test-Path -LiteralPath $f){Remove-Item -LiteralPath $f}}}
