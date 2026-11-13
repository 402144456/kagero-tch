Add-Type -AssemblyName Microsoft.VisualBasic
$in = Get-Content 'D:\金手指\_work\s2t_in.json' -Raw -Encoding UTF8 | ConvertFrom-Json
$out = @{}
foreach ($s in $in) {
    $t = [Microsoft.VisualBasic.Strings]::StrConv($s, [Microsoft.VisualBasic.VbStrConv]::TraditionalChinese)
    $out[$s] = $t
}
$out | ConvertTo-Json -Compress | Set-Content -Encoding UTF8 'D:\金手指\_work\s2t_out.json'
"converted " + $out.Count
