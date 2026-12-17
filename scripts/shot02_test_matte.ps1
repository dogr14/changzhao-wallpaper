# Run in PowerShell 7. The raw portrait bytes never pass through a paint/generative model.
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName PresentationCore
$root = (Resolve-Path "$PSScriptRoot/..").Path
$src = Join-Path $root 'sucai/校直去雾_去手环.jpg'
$out = Join-Path $root '02_processed/shot02_test'
$inspect = Join-Path $root '01_analysis/shot02_test'
New-Item -ItemType Directory -Force -Path $out,$inspect | Out-Null
$digest=(Get-FileHash -LiteralPath $src).Hash
if ($digest -ne 'BA32A33AC0DE1C94EFF70E4F1971C86E1B0C40E1D0EA1DBC0A43F50D81A88899') {throw 'Contour is for the original raised hand shot only'}
$source=[Windows.Media.Imaging.BitmapFrame]::Create([uri]$src)
$w=$source.PixelWidth
$h=$source.PixelHeight
if($source.Format.ToString() -ne 'Bgr32'){throw 'Unexpected pixel format'}
$data=[byte[]]::new($w*$h*4)
$source.CopyPixels($data,$w*4,0)
Add-Type -TypeDefinition @'
using System;
using System.Collections.Generic;
public static class FrameRaise {
 // Coordinates in units of six sensor pixels. Inner loops are negative space.
 static double[][] loops = {
 new double[] {
  463,-5,531,-5,541,47,554,50,587,65,621,78,639,85,661,99,682,117,701,141,734,166,
  766,198,794,232,826,270,857,312,891,360,918,399,937,433,940,449,937,460,926,477,909,504,895,526,
  867,564,838,597,817,621,845,659,861,685,878,725,901,766,910,789,911,807,906,836,896,872,881,923,
  494,923,487,875,497,851,501,839,501,809,498,779,501,751,505,721,513,692,514,657,513,623,
  511,582,511,550,506,529,513,485,500,455,498,425,503,387,501,355,506,320,515,299,523,281,516,248,
  506,195,501,165,489,148,485,132,486,126,495,126,491,110,478,99,468,84,472,74,475,74,469,44},
 new double[] {552,90,569,100,581,110,576,114,555,106}
 };
 const int W=8256,H=5504;
 static double clamp(double x){return Math.Max(0,Math.Min(1,x));}
 static double smooth(double x){x=clamp(x);return x*x*(3-2*x);}
 static double avg(byte[] a,int j,int k){
    j=4*j+k;int t=4*W;
    return (a[j]+a[j+8]+a[j-8]+a[j-t*2]+a[j+t*2])*.2;
 }
 public static byte[] Extract(byte[] rgb){
    byte[] mask=new byte[W*H];
    var cuts=new List<double>();
    // Even-odd scan conversion.
    for(int y=0;y<H;y++){
      cuts.Clear();double yy=(y+.5)/6;
      foreach(var pts in loops)for(int i=0,j=pts.Length-2;i<pts.Length;j=i,i+=2){
        if((pts[i+1]>yy)!=(pts[j+1]>yy))
          cuts.Add(6*(pts[i]+(pts[j]-pts[i])*(yy-pts[i+1])/(pts[j+1]-pts[i+1])));
      }
      cuts.Sort();
      for(int i=0;i<cuts.Count;i+=2)
        for(int x=(int)Math.Round(cuts[i]);x<(int)Math.Round(cuts[i+1]);x++)mask[y*W+x]=255;
    }
    // Estimate a normal and signed distance only in a narrow trimap.
    int L=1950,R=6400,S=R-L;
    var dist=new float[S*H];
    foreach(var pts in loops)for(int i=0,j=pts.Length-2;i<pts.Length;j=i,i+=2){
      double x0=6*pts[i],y0=6*pts[i+1],vx=6*pts[j]-x0,vy=6*pts[j+1]-y0;
      double l2=vx*vx+vy*vy;
      for(int y=Math.Max(0,(int)Math.Min(y0,y0+vy)-38);y<=Math.Min(H-1,(int)Math.Max(y0,y0+vy)+38);y++)
      for(int x=(int)Math.Min(x0,x0+vx)-38;x<=(int)Math.Max(x0,x0+vx)+38;x++){
        double dx=x+.5-x0,dy=y+.5-y0,t=clamp((dx*vx+dy*vy)/l2);
        double d=Math.Sqrt((dx-t*vx)*(dx-t*vx)+(dy-t*vy)*(dy-t*vy))+.001;
        int q=y*S+x-L;
        if(d<38 && (dist[q]==0||Math.Abs(dist[q])>d))dist[q]=(float)(mask[y*W+x]>0?d:-d);
      }
    }
    for(int y=0;y<H;y++)for(int x=L+5;x<R-5;x++){
      int j=y*W+x,q=y*S+x-L;
      double d=dist[q];
      if(d==0||Math.Abs(d)>29)continue;
      double dx=dist[q+4]-dist[q-4],dy=(y<4||y>=H-4)?0:dist[q+S*4]-dist[q-S*4];
      double len=Math.Sqrt(dx*dx+dy*dy)+1e-8; dx/=len;dy/=len;
      bool bow=y<150*6;
      bool insideArm=y<240*6;
      double rad=bow?12:(insideArm?15:26);
      int fg=Math.Clamp(y+(int)Math.Round((rad-d)*dy),3,H-4)*W+x+(int)Math.Round((rad-d)*dx);
      int bg=Math.Clamp(y-(int)Math.Round((rad+d)*dy),3,H-4)*W+x-(int)Math.Round((rad+d)*dx);
      double dot=0,norm=0;
      for(int k=0;k<3;k++){
        double b=avg(rgb,bg,k),v=avg(rgb,fg,k)-b;
        dot+=v*(rgb[j*4+k]-b);norm+=v*v;
      }
      double width=bow?9:(insideArm?12:22);
      double prior=smooth(.5+(d-1)/14);
      double confidence=smooth((Math.Sqrt(norm)-6)/24)*(1-smooth((Math.Abs(d)-width*.46)/(width*.54)));
      if(insideArm)confidence*=.57;
      if(y>820*6 && x>790*6 && x<855*6)confidence*=.34;
      double a=prior*(1-confidence)+smooth((dot/(norm+1)-.14)/.80)*confidence;
      mask[j]=(byte)Math.Round(255*clamp(a));
    }
    for(int i=0;i<mask.Length;i++)rgb[4*i+3]=mask[i];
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
$mask=[FrameRaise]::Extract($data)
Write-ShotChannel $mask ([Windows.Media.PixelFormats]::Gray8) $w "$out/alpha.png" $null
Write-ShotChannel $data ([Windows.Media.PixelFormats]::Bgra32) ($w*4) "$out/portrait.png" $source.ColorContexts
$read=[Windows.Media.Imaging.BitmapFrame]::Create([uri]"$out/portrait.png")
$test=[byte[]]::new($data.Length)
$read.CopyPixels($test,$w*4,0)
$stats=[FrameRaise]::Compare($data,$test)
$record=[ordered]@{source='sucai/校直去雾_去手环.jpg';sha256=$digest;image=@($w,$h);canvas=@(9792,5508);offset=@(768,2);format=$read.Format.ToString();icc_bytes=$read.ColorContexts[0].OpenProfileStream().Length;rgb_changed_vs_WIC=$stats[0];alpha_changed=$stats[1];opaque=$stats[2];semi=$stats[3];mask='02_processed/shot02_test/alpha.png';rgba='02_processed/shot02_test/portrait.png'}
$record | ConvertTo-Json | Set-Content "$inspect/portrait.json"
$record
if ($stats[0] -or $stats[1]) {throw 'Texture roundtrip mismatch'}
