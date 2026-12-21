[CmdletBinding(SupportsShouldProcess)]
param([ValidateSet('ativar','remover','conferir')][string]$Acao='conferir')
$ErrorActionPreference='Stop'
$exe=Join-Path $PSScriptRoot 'tucano.exe'
if(!(Test-Path -LiteralPath $exe -PathType Leaf)){throw 'Mantenha o executavel na pasta da versao Rust.'}
$entries=foreach($ext in '.jpg','.jpeg','.png','.webp'){
 foreach($cmd in @(
 @{name='Fila';title='Tucano 2.0 (Estúdio)';arg='--menu';mode='Player'}
 @{name='Flash';title='Tucano Flash 2.0 (Estúdio)';arg='--ampliar';mode='Single'}
 )){
 [pscustomobject]@{Key="Software\Classes\SystemFileAssociations\$ext\shell\TucanoStudio$($cmd.name)";Title=$cmd.title;Mode=$cmd.mode;Command=('"'+$exe+'" '+$cmd.arg+' "%1"')}
 }
}
$entries+=[pscustomobject]@{Key='Software\Classes\Directory\shell\TucanoStudioPasta';Title='Tucano 2.0 (Estúdio)';Mode='Single';Command=('"'+$exe+'" --pasta "%1"')}
$cu=[Microsoft.Win32.Registry]::CurrentUser
foreach($item in $entries){
 $k=$cu.OpenSubKey($item.Key)
 if($null -ne $k){
  try {if($k.GetValue('TucanoStudioOwner') -ne $exe){throw 'Outra copia usa esta chave.'}}finally{$k.Dispose()}
 }
 if($Acao -eq 'conferir'){$item;continue}
 if(!$PSCmdlet.ShouldProcess($item.Key,$Acao)){continue}
 if($Acao -eq 'remover'){
  if($null -ne $k){$cu.DeleteSubKey($item.Key+'\command',$false);$cu.DeleteSubKey($item.Key,$false)}
  continue
 }
 $verb=$cu.CreateSubKey($item.Key)
 try{
  $verb.SetValue('TucanoStudioOwner',$exe)
  $verb.SetValue('MUIVerb',$item.Title)
  $verb.SetValue('NeverDefault','')
  $verb.SetValue('MultiSelectModel',$item.Mode)
  $verb.SetValue('Icon','"'+$exe+'",0')
  $c=$verb.CreateSubKey('command')
  try{$c.SetValue('',$item.Command)}finally{$c.Dispose()}
 }finally{$verb.Dispose()}
}
