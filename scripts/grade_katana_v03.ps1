param([ValidateSet('forest','dojo','all')][string]$Shot='all')
$ErrorActionPreference='Stop'
Set-Location -LiteralPath "$PSScriptRoot/.."
$ff=(& ./.venv-wallpaper/Scripts/python.exe -c 'import imageio_ffmpeg as f;print(f.get_ffmpeg_exe())')
$out='05_render/preview/shot03_gallery_v03'
$null=New-Item -ItemType Directory -Force -Path "$out/clip"
function Convert-GalleryPlates([string]$SourceDir,[int]$First,[string]$Curve) {
    if(!(Test-Path -LiteralPath ("$SourceDir/f{0:D4}.png" -f ($First+239)))){throw 'Missing source plate'}
    & $ff -loglevel error -y -threads 3 -framerate 30 -start_number $First -i "$SourceDir/f%04d.png" -filter_threads 5 -vf "curves=all='$Curve',format=rgba" -frames:v 240 -compression_level 3 -threads 4 -start_number $First "$out/clip/f%04d.png"
    if ($LASTEXITCODE -ne 0) {throw 'Grade failed'}
}
if ($Shot -ne 'dojo') {Convert-GalleryPlates '05_render/preview/shot01_detail/clip' 1 '0/0.010 0.06/0.093 0.16/0.204 0.35/0.384 0.64/0.653 1/1'}
if ($Shot -ne 'forest') {Convert-GalleryPlates "$out/dojo" 241 '0/0.011 0.06/0.088 0.16/0.196 0.35/0.379 0.64/0.647 1/1'}
