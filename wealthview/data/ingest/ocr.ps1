# ocr.ps1 - text from a scanned PDF (or a picture) with the PDF renderer and the OCR engine built into Windows 10/11.
# No install, no internet: everything stays on this computer. ASCII only. Called by ocr.py.
# Usage: powershell -NoProfile -ExecutionPolicy Bypass -File ocr.ps1 -InFile a.pdf -OutFile out.jsonl [-Lang de-DE] [-MaxPages 10]
# out.jsonl = one JSON per page: {"page","err","lines":[[text,x,y,w,h,slope,wordHeight],...]}
# Exit 2 = no OCR language installed (Settings > Time & language > Language).
# Origin: HealthView app/ocr.ps1 (claude-kit windows-ocr); PDF pages through Windows.Data.Pdf added here.
param([Parameter(Mandatory=$true)][string]$InFile,[Parameter(Mandatory=$true)][string]$OutFile,[string]$Lang='',[int]$MaxPages=10)
$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$null=[Windows.Storage.StorageFile,Windows.Storage,ContentType=WindowsRuntime]
$null=[Windows.Storage.Streams.InMemoryRandomAccessStream,Windows.Storage.Streams,ContentType=WindowsRuntime]
$null=[Windows.Data.Pdf.PdfDocument,Windows.Data.Pdf,ContentType=WindowsRuntime]
$null=[Windows.Media.Ocr.OcrEngine,Windows.Foundation,ContentType=WindowsRuntime]
$null=[Windows.Graphics.Imaging.BitmapDecoder,Windows.Graphics,ContentType=WindowsRuntime]
$null=[Windows.Globalization.Language,Windows.Globalization,ContentType=WindowsRuntime]
$ext=[System.WindowsRuntimeSystemExtensions].GetMethods()
$asTask=($ext|Where-Object{$_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1'})[0]
$asAction=($ext|Where-Object{$_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncAction'})[0]
function Await($op,[Type]$t){$task=$asTask.MakeGenericMethod($t).Invoke($null,@($op));$null=$task.Wait(-1);$task.Result}
function AwaitAction($op){$null=$asAction.Invoke($null,@($op)).Wait(-1)}
$enc=New-Object System.Text.UTF8Encoding($false)
$w=New-Object System.IO.StreamWriter($OutFile,$false,$enc)
$engine=$null
if($Lang){try{$engine=[Windows.Media.Ocr.OcrEngine]::TryCreateFromLanguage([Windows.Globalization.Language]::new($Lang))}catch{}}
if(-not $engine){$engine=[Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages()}
if(-not $engine){$w.WriteLine('{"page":0,"err":"no Windows OCR language installed","lines":[]}');$w.Close();exit 2}
$max=[Windows.Media.Ocr.OcrEngine]::MaxImageDimension

function Read-Turned($s,$turn){
  $d=Await ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($s)) ([Windows.Graphics.Imaging.BitmapDecoder])
  $big=[Math]::Max($d.PixelWidth,$d.PixelHeight);$k=1.0
  if($big -gt $max){$k=$max/$big}
  $tr=New-Object Windows.Graphics.Imaging.BitmapTransform
  $tr.ScaledWidth=[uint32]([Math]::Floor($d.PixelWidth*$k));$tr.ScaledHeight=[uint32]([Math]::Floor($d.PixelHeight*$k))
  if($turn){$tr.Rotation=[Windows.Graphics.Imaging.BitmapRotation]$turn}
  $b=Await ($d.GetSoftwareBitmapAsync([Windows.Graphics.Imaging.BitmapPixelFormat]::Bgra8,[Windows.Graphics.Imaging.BitmapAlphaMode]::Premultiplied,$tr,[Windows.Graphics.Imaging.ExifOrientationMode]::RespectExifOrientation,[Windows.Graphics.Imaging.ColorManagementMode]::DoNotColorManage)) ([Windows.Graphics.Imaging.SoftwareBitmap])
  $r=Await ($engine.RecognizeAsync($b)) ([Windows.Media.Ocr.OcrResult])
  $b.Dispose()
  foreach($ln in $r.Lines){
    $x1=1e9;$y1=1e9;$x2=0;$y2=0
    foreach($wd in $ln.Words){$q=$wd.BoundingRect;if($q.X -lt $x1){$x1=$q.X};if($q.Y -lt $y1){$y1=$q.Y};if($q.X+$q.Width -gt $x2){$x2=$q.X+$q.Width};if($q.Y+$q.Height -gt $y2){$y2=$q.Y+$q.Height}}
    $ws=@($ln.Words);$sl=0
    if($ws.Count -ge 2){$a=$ws[0].BoundingRect;$z=$ws[$ws.Count-1].BoundingRect;$dx=($z.X+$z.Width/2)-($a.X+$a.Width/2);if($dx -gt 1){$sl=(($z.Y+$z.Height/2)-($a.Y+$a.Height/2))/$dx}}
    ,@($ln.Text,[int]$x1,[int]$y1,[int]($x2-$x1),[int]($y2-$y1),[Math]::Round($sl,4),[int]($ws[0].BoundingRect.Height))
  }
}
# How much a reading looks like real text: letters in plain words, and common German / English words count extra (upside-down text has none).
$common='\b(der|die|das|und|von|vom|zum|zur|mit|auf|ist|den|des|ihr|ihre|sie|wir|f.r|EUR|GmbH|the|and|of|for|from|with|this|your|total|date)\b'
function Measure-Common($lines){$n=0;foreach($l in $lines){$n+=[regex]::Matches([string]$l[0],$common,'IgnoreCase').Count};$n}
function Measure-Text($lines){$n=30*(Measure-Common $lines);foreach($l in $lines){foreach($m in [regex]::Matches([string]$l[0],'(?<!\S)\p{L}\p{Ll}{2,}(?=[.,:;]?(\s|$))')){$n+=$m.Length}};$n}
function Read-Stream($s){
  $best=@(Read-Turned $s '')
  if((Measure-Common $best) -eq 0){       # no ordinary word found: the page may have been scanned sideways or upside down
    $score=(Measure-Text $best)+20
    foreach($turn in 'Clockwise90Degrees','Clockwise180Degrees','Clockwise270Degrees'){$t=@(Read-Turned $s $turn);$n=Measure-Text $t;if($n -gt $score){$best=$t;$score=$n}}
  }
  foreach($l in $best){,$l}
}
function Write-Page($n,$lines,$err){
  $o=[ordered]@{page=$n;err=$err;lines=@($lines)}
  $w.WriteLine(($o|ConvertTo-Json -Compress -Depth 5));$w.Flush()
}

try{
  $f=Await ([Windows.Storage.StorageFile]::GetFileFromPathAsync($InFile)) ([Windows.Storage.StorageFile])
  if([System.IO.Path]::GetExtension($InFile) -ne '.pdf'){
    $s=Await ($f.OpenAsync([Windows.Storage.FileAccessMode]::Read)) ([Windows.Storage.Streams.IRandomAccessStream])
    Write-Page 1 @(Read-Stream $s) '';$s.Dispose()
  }else{
    $pdf=Await ([Windows.Data.Pdf.PdfDocument]::LoadFromFileAsync($f)) ([Windows.Data.Pdf.PdfDocument])
    for($i=0;$i -lt [Math]::Min([int]$pdf.PageCount,$MaxPages);$i++){
      try{
        $pg=$pdf.GetPage([uint32]$i)
        $k=[Math]::Min(2.5,$max/[Math]::Max($pg.Size.Width,$pg.Size.Height))      # 96 dpi x 2.5 = 240 dpi, never above what the engine takes
        $op=New-Object Windows.Data.Pdf.PdfPageRenderOptions
        $op.DestinationWidth=[uint32][Math]::Floor($pg.Size.Width*$k);$op.DestinationHeight=[uint32][Math]::Floor($pg.Size.Height*$k)
        $s=New-Object Windows.Storage.Streams.InMemoryRandomAccessStream
        AwaitAction ($pg.RenderToStreamAsync($s,$op))
        Write-Page ($i+1) @(Read-Stream $s) ''
        $s.Dispose();$pg.Dispose()
      }catch{Write-Page ($i+1) @() $_.Exception.Message}
    }
  }
}catch{Write-Page 0 @() $_.Exception.Message}
$w.Close()
