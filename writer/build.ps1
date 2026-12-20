param([string]$Destination = (Join-Path $PSScriptRoot 'out'))
$ErrorActionPreference = 'Stop'
$compiler = "$env:windir\Microsoft.NET\Framework64\v4.0.30319\csc.exe"
$wpf = Join-Path (Split-Path $compiler) WPF
$refs = 'PresentationCore','PresentationFramework','WindowsBase','ReachFramework'
$argsList = @('/nologo','/target:winexe','/optimize+','/codepage:65001','/platform:anycpu')
foreach ($dll in $refs) { $argsList += "/r:$wpf\$dll.dll" }
$argsList += @('/r:System.Xaml.dll','/r:System.Web.Extensions.dll','/r:System.IO.Compression.dll','/r:System.IO.Compression.FileSystem.dll',"/r:$wpf\System.Printing.dll")
[void][IO.Directory]::CreateDirectory((Join-Path $Destination 'Letters'))
$argsList += @("/win32icon:$PSScriptRoot\Tailpiece.ico","/resource:$PSScriptRoot\Tailpiece.ico,Tailpiece.ico","/resource:$PSScriptRoot\Desk.xaml,Desk.xaml","/resource:$PSScriptRoot\letters.txt,letters.txt","/out:$Destination\Tailpiece.exe")
& $compiler @argsList (Get-ChildItem "$PSScriptRoot\*.cs").FullName
if ($LASTEXITCODE) { throw 'Compilation failed' }
