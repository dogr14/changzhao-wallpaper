# Grade each reference plate and gently match the new foreground to its depth of field.
param([ValidateSet('A','B','Both')][string]$Variant='Both')
$ErrorActionPreference='Stop'
Set-Location -LiteralPath "$PSScriptRoot/.."
$ff=(& ./.venv-wallpaper/Scripts/python.exe -c 'import imageio_ffmpeg as f;print(f.get_ffmpeg_exe())')
$preview='05_render/preview'
$out="$preview/shot03_gallery_v02"
$null=New-Item -ItemType Directory -Force -Path "$out/A/clip","$out/B/clip"
function Merge-GalleryPass([string]$style,[int]$start,[int]$last){
    $folder=if($start -le 240){'shot01_detail'}elseif($start -lt 359){'shot02_fire'}else{'shot02_lantern'}
    $curve=if($start -le 240){'0/0.010 0.06/0.093 0.16/0.204 0.35/0.384 0.64/0.653 1/1'}else{'0/0.011 0.06/0.088 0.16/0.196 0.35/0.379 0.64/0.647 1/1'}
    $filter="[0:v]curves=all='$curve'[a];[1:v]format=gbrap,gblur=sigma=0.77:steps=2,format=rgba[b];[a][b]overlay=format=rgb:shortest=1,format=rgba"
    & $ff -loglevel error -y -threads 3 -framerate 30 -start_number $start -i "$preview/$folder/clip/f%04d.png" -threads 3 -framerate 30 -start_number $start -i "$out/$style/alpha/f%04d.png" -filter_complex_threads 5 -filter_complex $filter -frames:v ($last-$start+1) -compression_level 3 -threads 4 -start_number $start "$out/$style/clip/f%04d.png"
    if($LASTEXITCODE -ne 0){throw 'Grade failed'}
    Write-Output "$style | $start .. $last"
}
foreach ($version in @('B','A')) {
    if ($Variant -eq 'Both' -or $Variant -eq $version) {
        Merge-GalleryPass $version 1 240
        Merge-GalleryPass $version 241 358
        Merge-GalleryPass $version 359 480
    }
}
