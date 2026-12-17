# Rebuild the A/B wallpaper previews from the original scene files and the approved plates.
param(
    [string]$Blender='E:/blender/blender.exe',
    [ValidateSet('Both','B','A')][string]$Variant='Both'
)
$ErrorActionPreference='Stop'
Set-Location -LiteralPath "$PSScriptRoot/.."
$out='05_render/preview/shot03_gallery_v02'
$scenes=@('','shot01_detail_v05','shot02_lantern_v03','shot03_gallery_v01')
function Invoke-GalleryRender([int]$Act,[string]$Look,[string]$Mode,[int]$Width,[int]$Samples,[int[]]$Frames) {
    $inputName=$scenes[$Act]
    & $Blender -b "04_blender/scenes/$inputName.blend" -t 6 --python-exit-code 1 -P scripts/gallery_v02.py -- $Act $Look $Mode $Width $Samples @Frames
    if ($LASTEXITCODE -ne 0) {throw "Blender failed on $inputName $Look $Mode"}
}
function Test-GalleryLoop([string]$selection) {
    & ./.venv-wallpaper/Scripts/python.exe -u scripts/check_gallery_v02.py $selection
    if ($LASTEXITCODE -ne 0) {throw "Verification failed for $selection"}
}
$null=New-Item -ItemType Directory -Path $out -Force
foreach ($look in @('B','A')) {
    if ($Variant -ne 'Both' -and $Variant -ne $look) {continue}
    Invoke-GalleryRender 1 $look alpha 1280 30 @(1,240)
    Invoke-GalleryRender 2 $look alpha 1280 30 @(241,480)
    & ./scripts/grade_gallery_v02.ps1 -Variant $look
    if ($look -eq 'B' -or !(Test-Path "$out/B/mask/f0752.png")) {
        Invoke-GalleryRender 3 B mask 640 20 @(739,752)
    }
    Invoke-GalleryRender 3 $look clip 1280 28 @(481,780)
    Invoke-GalleryRender 3 $look key 3840 36 @(674)
    Test-GalleryLoop $look
}
if ($Variant -eq 'Both') {Test-GalleryLoop compare}
