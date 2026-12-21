param([string]$Compiler="zig")
$ErrorActionPreference='Stop'
$root=(Resolve-Path "$PSScriptRoot\..\..").Path
$vendor=Join-Path $root 'vendor\cnc-ddraw-7.1.0.0'
Push-Location $vendor
try{
 [IO.File]::WriteAllLines("$vendor\inc\git.h",@('#define GIT_COMMIT "v7.1.0.0"','#define GIT_BRANCH "SteelHD"'),[Text.Encoding]::ASCII)
 $s=[IO.File]::ReadAllText("$vendor\src\render_ogl.c")
 function Add-SteelCode([string]$match,[string]$body){
  if($script:s.Split([string[]]@($match),[StringSplitOptions]::None).Count -ne 2){throw "Unexpected renderer: $match"}
  $script:s=$script:s.Replace($match,$body)
 }
 Add-SteelCode 'static OGLRENDERER g_ogl;' "static OGLRENDERER g_ogl;`n#include `"steel_hd.h`""
 Add-SteelCode 'g_ddraw.primary->palette->data_bgr);' "g_ddraw.primary->palette->data_bgr);`n if(sh.tex[0])sh_palette(g_ddraw.primary->palette->data_bgr);"
 Add-SteelCode 'glPixelStorei(GL_UNPACK_ROW_LENGTH, 0);' @'
glPixelStorei(GL_UNPACK_ROW_LENGTH, 0);
if(g_ddraw.bpp==8 && !g_ogl.shader2_program && g_ogl.shader1_program) {
 sh_update(g_ogl.shader1_program,(const BYTE*)g_ddraw.primary->surface,
           row_len ? row_len : g_ddraw.width,g_ddraw.width,g_ddraw.height);
 if(sh.active && g_ddraw.primary->palette)sh_palette(g_ddraw.primary->palette->data_bgr);
}
'@
 Add-SteelCode '/* apply filter */' "/* apply filter */`n glUseProgram(g_ogl.shader1_program); sh_draw();"
 Add-SteelCode 'glDeleteTextures(TEXTURE_COUNT, g_ogl.surface_tex_ids);' "sh_remove();`n glDeleteTextures(TEXTURE_COUNT, g_ogl.surface_tex_ids);"
 $unit="$root\checks\steel_renderer.c"
 [IO.File]::WriteAllText($unit,$s,[Text.UTF8Encoding]::new($false))
 $src=(Get-ChildItem src -Recurse -Filter *.c | Where-Object Name -ne 'render_ogl.c').FullName
 & $Compiler cc -target x86-windows-gnu -march=pentium4 -shared -s -O2 -Iinc "-I$PSScriptRoot" -std=gnu99 -Wno-incompatible-pointer-types -Wno-implicit-function-declaration -Wno-int-conversion -Wno-ignored-attributes @src $unit exports.def res.rc -lgdi32 -lwinmm -lole32 -lmsimg32 -lavifil32 -luuid -o "$root\checks\SteelHD.dll"
 if($LASTEXITCODE){throw "Renderer compile failed"}
}finally{Pop-Location}
