# Run in PowerShell 7. The raw portrait bytes never pass through a paint/generative model.
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName PresentationCore
$root = (Resolve-Path "$PSScriptRoot/..").Path
$src = Join-Path $root 'sucai/dc379e6714ee0eca6f26b0842b522b07.jpg'
$out = Join-Path $root '02_processed/shot03_gallery'
$inspect = Join-Path $root '01_analysis/shot03_gallery'
New-Item -ItemType Directory -Force -Path $out,$inspect | Out-Null
$digest=(Get-FileHash -LiteralPath $src).Hash
if ($digest -ne '407AFF9EA3BBFEDCF5816B711D3AE3C420901753CFE63575AA7588559B1EF818') {throw 'Contour is for the original gallery shot only'}
$source=[Windows.Media.Imaging.BitmapFrame]::Create([uri]$src)
$w=$source.PixelWidth
$h=$source.PixelHeight
if($source.Format.ToString() -ne 'Bgr32'){throw 'Unexpected pixel format'}
$data=[byte[]]::new($w*$h*4)
$source.CopyPixels($data,$w*4,0)
Add-Type -TypeDefinition @'
using System;
using System.Collections.Generic;
public static class FrameGlance {
 // Coordinates in the 1800 x 1200 full-frame view. Never resample the original.
 static double[][] loops = {
 new double[]{570,1206,581,1168,600,1126,625,1071,655,1015,681,963,704,929,714,904,722,877,718,863,722,854,697,803,652,799,628,792,597,798,570,809,534,833,517,847,515,864,509,873,516,924,529,1009,536,1059,531,1138,538,1207,498,1207,491,1137,490,1063,479,982,463,878,449,874,437,862,432,841,441,823,458,806,487,797,521,792,538,786,558,771,598,748,635,717,648,689,663,662,682,630,713,585,748,535,761,515,768,495,769,470,765,416,764,407,757,402,752,393,753,382,759,374,769,360,760,357,760,351,769,342,785,335,802,332,811,333,841,365,845,362,843,325,839,304,834,273,835,264,840,258,845,259,851,267,862,247,876,213,893,181,910,154,931,135,949,115,961,106,987,98,1010,84,1027,79,1040,80,1064,85,1083,79,1103,65,1124,56,1137,48,1154,56,1174,68,1191,94,1208,138,1223,177,1235,221,1239,262,1233,313,1231,365,1228,394,1236,403,1233,417,1238,461,1236,505,1240,578,1244,647,1247,730,1254,800,1260,885,1256,936,1242,950,1233,907,1215,824,1194,869,1179,913,1157,940,1118,979,1111,1003,1122,1055,1104,1032,1096,1014,1084,1062,1076,1118,1085,1176,1095,1206},
 new double[]{833,536,842,498,856,466,866,447,872,428,881,429,879,463,878,498,859,512},
 };
 const int W=8256,H=5504;
 const double S=W/1800.0;
 static double clamp(double v){return v<0?0:v>1?1:v;}
 static double smooth(double a){a=clamp(a);return a*a*(3-2*a);}
 static double pix(byte[] rgb,int x,int y,int k){
     int i=4*(Math.Clamp(x,3,W-4)+Math.Clamp(y,3,H-4)*W)+k;
     return (rgb[i]*2+rgb[i-8]+rgb[i+8]+rgb[i-8*W]+rgb[i+8*W])/6.0;
 }
 public static byte[] Extract(byte[] rgb){
   var mask=new byte[W*H];
   var cuts=new List<double>();
   const int L=1730,R=6280,N=R-L;
   for(int y=0;y<H;y++){
     cuts.Clear();double yy=(y+.5)/S;
     foreach(var path in loops) for(int j=path.Length-2,i=0;i<path.Length;j=i,i+=2)
       if((path[j+1]>yy)!=(path[i+1]>yy))
          cuts.Add(S*(path[i]+(yy-path[i+1])*(path[j]-path[i])/(path[j+1]-path[i+1])));
     cuts.Sort();
     for(int i=0;i<cuts.Count;i+=2)Array.Fill(mask,(byte)255,y*W+(int)Math.Round(cuts[i]),(int)Math.Round(cuts[i+1])-(int)Math.Round(cuts[i]));
   }
   var ds=new float[N*H];
   foreach(var path in loops) for(int j=path.Length-2,i=0;i<path.Length;j=i,i+=2){
     double x0=S*path[i],y0=S*path[i+1],dx=S*path[j]-x0,dy=S*path[j+1]-y0,dd=dx*dx+dy*dy;
     for(int y=Math.Max(0,(int)Math.Min(y0,y0+dy)-94);y<=Math.Min(H-1,(int)Math.Max(y0,y0+dy)+94);y++)
     for(int x=(int)Math.Min(x0,x0+dx)-94;x<=(int)Math.Max(x0,x0+dx)+94;x++){
       double ax=x+.5-x0,ay=y+.5-y0,t=clamp((ax*dx+ay*dy)/dd);
       double dist=Math.Sqrt((ax-t*dx)*(ax-t*dx)+(ay-t*dy)*(ay-t*dy))+.0001;
       int q=y*N+x-L;
       if(dist<94 && (ds[q]==0||Math.Abs(ds[q])>dist)) ds[q]=(float)(mask[y*W+x]==0?-dist:dist);
     }
   }
   for(int y=0;y<H;y++)for(int x=L+6;x<R-6;x++){
     int t=y*W+x,q=y*N+x-L;
     double X=x/S,Y=y/S,d=ds[q];
     bool fly=(X>1185 && X<1327 && Y>42 && Y<644)||(X>1100&&X<1220&&Y<105);
     bool hair=(Y<245&&X>853)||(X>1134&&Y<940);
     if(d==0||Math.Abs(d)>80){
       if(!fly || mask[t]>0)continue;
       d=-81;
     }
     double nx=ds[q+4]-ds[q-4],ny=y<4||y>=H-4?0:ds[q+N*4]-ds[q-N*4];
     double len=Math.Sqrt(nx*nx+ny*ny)+.0001; nx/=len;ny/=len;
     bool unfocused=X<624||Y>854;
     double rad=hair?61:unfocused?50:29;
     double width=hair?35:unfocused?41:18;
     int fx=(int)Math.Round(x+(rad-d)*nx),fy=(int)Math.Round(y+(rad-d)*ny);
     int bx=(int)Math.Round(x-(rad+d)*nx),by=(int)Math.Round(y-(rad+d)*ny);
     double dot=0,norm=0;
     for(int k=0;k<3;k++){
        double b=pix(rgb,bx,by,k),diff=pix(rgb,fx,fy,k)-b;
        dot+=(rgb[t*4+k]-b)*diff;norm+=diff*diff;
     }
     double prior=smooth(.5+(d-1)/width);
     double conf=smooth((Math.Sqrt(norm)-15)/44)*(1-smooth((Math.Abs(d)-rad*.47)/(rad*.48)));
     if(!hair)conf*=unfocused?.56:.89;
     double coverage=smooth((dot/(norm+1)-.055)/.89);
     double alpha=prior*(1-conf)+coverage*conf;
     if(fly&&d<0){
         double b=rgb[t*4],g=rgb[t*4+1],avg=pix(rgb,x+19,y,0)*.5+pix(rgb,x-19,y,0)*.5;
         double extra=clamp((b-avg-5)/96)*smooth((b-41)/51)*smooth((g-28)/44);
         alpha=Math.Max(alpha,extra*.90);
     }
     if(Y<247 && X>852 && X<967 && d<30){
         var redness=rgb[t*4+2]-.5*(rgb[t*4]+rgb[t*4+1]);
         alpha*=1-smooth((redness-15)/25);
     }
     if(hair && d>5)alpha=Math.Max(alpha,smooth((d-5)/18));
     if(!hair && d<0 && unfocused)alpha*=smooth((d+24)/20);
     if(Y>787 && Y<1000 && X>1150){
         double silver=rgb[t*4]-.55*rgb[t*4+2];
         alpha*=.08+.92*smooth((silver-1)/43);
     }
     mask[t]=(byte)Math.Round(clamp(alpha)*255);
   }
   for(int i=0;i<mask.Length;i++)rgb[i*4+3]=mask[i];
   return mask;
 }
 public static long[] Compare(byte[] a,byte[] b){
    long[] counts=new long[4];
    for(int i=0;i<a.Length;i+=4){
       if(a[i]!=b[i]||a[i+1]!=b[i+1]||a[i+2]!=b[i+2])counts[0]++;
       if(a[i+3]!=b[i+3])counts[1]++;
       if(b[i+3]==255)counts[2]++;
       else if(b[i+3]!=0)counts[3]++;
    }
    return counts;
 }
}
'@
function Write-ShotChannel($bytes,$format,$stride,$file,$icc) {
    $bitmap=[Windows.Media.Imaging.BitmapSource]::Create($w,$h,96,96,$format,$null,$bytes,$stride)
    $encoder=[Windows.Media.Imaging.PngBitmapEncoder]::new()
    $encoder.Frames.Add([Windows.Media.Imaging.BitmapFrame]::Create($bitmap,$null,$null,$icc))
    $stream=[IO.File]::Create($file)
    try {$encoder.Save($stream)} finally {$stream.Dispose()}
}
$mask=[FrameGlance]::Extract($data)
Write-ShotChannel $mask ([Windows.Media.PixelFormats]::Gray8) $w "$out/alpha.png" $null
Write-ShotChannel $data ([Windows.Media.PixelFormats]::Bgra32) ($w*4) "$out/portrait.png" $source.ColorContexts
$read=[Windows.Media.Imaging.BitmapFrame]::Create([uri]"$out/portrait.png")
$test=[byte[]]::new($data.Length)
$read.CopyPixels($test,$w*4,0)
$stats=[FrameGlance]::Compare($data,$test)
$record=[ordered]@{source='sucai/dc379e6714ee0eca6f26b0842b522b07.jpg';sha256=$digest;image=@($w,$h);canvas=@(9792,5508);offset=@(768,2);format=$read.Format.ToString();icc_bytes=$(if($read.ColorContexts){$read.ColorContexts[0].OpenProfileStream().Length}else{0});rgb_changed_vs_WIC=$stats[0];alpha_changed=$stats[1];opaque=$stats[2];semi=$stats[3];mask='02_processed/shot03_gallery/alpha.png';rgba='02_processed/shot03_gallery/portrait.png'}
$record | ConvertTo-Json | Set-Content "$inspect/portrait.json"
$record
if ($stats[0] -or $stats[1]) {throw 'Texture roundtrip mismatch'}
