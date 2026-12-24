using System.IO;
// Public entry point for Install-HD.ps1; HDUpgrade itself stays internal to the launcher.
public static class HDInstall {
 public static void Upgrade(string basePack,string delta,string output,string pak){HDUpgrade.Build(basePack,delta,output,pak);}
}
