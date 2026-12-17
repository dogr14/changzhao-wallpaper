# Run in PowerShell 7. The raw portrait bytes never pass through a paint/generative model.
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName PresentationCore
$root = (Resolve-Path "$PSScriptRoot/..").Path
$src = Join-Path $root 'sucai/DSC_2469.jpg'
$out = Join-Path $root '02_processed/shot01'
$inspect = Join-Path $root '01_analysis/shot01'
New-Item -ItemType Directory -Force -Path $out,$inspect | Out-Null
$digest=(Get-FileHash -LiteralPath $src).Hash
if ($digest -ne '49AE01753F461326348F4643C077FD9C8930D3258DCBB2F8D3430F27CBABA807') {throw 'Contour is for the original DSC_2469 only'}
$source=[Windows.Media.Imaging.BitmapFrame]::Create([uri]$src)
$w=$source.PixelWidth
$h=$source.PixelHeight
if($source.Format.ToString() -ne 'Bgr32'){throw 'Unexpected pixel format'}
$data=[byte[]]::new($w*$h*4)
$source.CopyPixels($data,$w*4,0)
Add-Type -TypeDefinition @'
using System;
using System.Collections.Generic;
public static class Frame2469 {
 // Coordinates in units of six sensor pixels. Inner loops are negative space.
 static double[][] loops = {
 new double[] {
  448,921,451,896,456,885,467,873,479,864,496,845,464,831,429,816,401,799,378,783,368,774,357,767,351,759,349,750,
  350,741,355,726,365,706,378,686,395,663,417,636,420,630,421,625,428,618,438,603,446,588,453,571,457,559,461,551,
  469,547,481,534,492,518,503,499,513,492,525,479,537,470,557,460,571,453,590,456,619,455,
  620,438,624,427,629,407,634,391,639,379,648,365,637,364,630,365,617,365,607,362,606,354,610,352,
  628,352,630,346,640,347,632,339,624,331,624,326,625,323,623,310,624,285,627,265,624,240,628,228,634,213,635,200,642,187,
  644,179,650,166,661,153,677,138,692,133,701,121,707,106,713,96,722,90,728,89,738,93,749,94,763,100,774,108,
  782,120,792,119,803,121,817,124,832,130,839,139,843,149,858,161,859,166,873,180,883,193,892,207,901,224,
  915,243,922,252,927,267,926,276,917,301,932,290,937,289,942,292,943,297,939,303,933,308,914,314,
  913,327,925,348,930,360,940,377,940,384,935,385,932,381,926,370,928,384,927,405,930,418,947,451,966,491,
  1008,444,1015,445,1026,452,1046,474,1034,493,1022,508,1014,519,1000,538,970,575,
  978,579,981,585,980,598,973,610,968,618,966,644,963,657,960,695,955,733,951,751,947,759,937,768,929,782,923,792,915,798,
  900,801,885,801,870,809,853,818,838,826,829,839,812,852,808,870,815,878,817,895,825,921},
 new double[] {455,716,472,698,485,685,496,672,506,657,515,655,526,647,536,638,525,656,517,677,510,692,506,707,506,720,511,733,508,751,513,762,524,779,510,769,498,759,480,744,466,730},
 new double[] {864,485,868,478,880,481,892,478,904,480,913,494,921,501,920,520,908,520,896,513,880,504}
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
      bool bow=(y>1710&&y<2350&&(x>5460||x<3900));
      bool insideArm=(x>=450*6&&x<539*6&&y>635*6&&y<786*6);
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
$mask=[Frame2469]::Extract($data)
Write-ShotChannel $mask ([Windows.Media.PixelFormats]::Gray8) $w "$out/alpha.png" $null
Write-ShotChannel $data ([Windows.Media.PixelFormats]::Bgra32) ($w*4) "$out/portrait.png" $source.ColorContexts
$read=[Windows.Media.Imaging.BitmapFrame]::Create([uri]"$out/portrait.png")
$test=[byte[]]::new($data.Length)
$read.CopyPixels($test,$w*4,0)
$stats=[Frame2469]::Compare($data,$test)
$record=[ordered]@{source='sucai/DSC_2469.jpg';sha256=$digest;image=@($w,$h);canvas=@(9792,5508);offset=@(768,2);format=$read.Format.ToString();icc_bytes=$read.ColorContexts[0].OpenProfileStream().Length;rgb_changed_vs_WIC=$stats[0];alpha_changed=$stats[1];opaque=$stats[2];semi=$stats[3];mask='02_processed/shot01/alpha.png';rgba='02_processed/shot01/portrait.png'}
$record | ConvertTo-Json | Set-Content "$inspect/portrait.json"
$record
if ($stats[0] -or $stats[1]) {throw 'Texture roundtrip mismatch'}
