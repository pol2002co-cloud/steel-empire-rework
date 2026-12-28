using System;
using System.IO;
using System.IO.Compression;

// Call only after verifying the original HD pack, installed patch104.pak,
// and delta. The caller also checks the result before replacing the pack.
internal static class HDUpgrade {
    // v0.44 redrew 18 pixels of one medal in patch104.pak. The HD downloads were
    // made against the earlier bytes, so both build steps read the pack through here.
    static readonly int[] MedalAt={1430537,1430538,1430550,1430552,1430553,1430568,1430570,1430571,1430586,1430587,1430588,1430589,1430590,1430604,1430605,1430606,1430607,1430609};
    static readonly byte[] MedalOld={161,164,169,167,169,169,167,161,167,167,169,167,167,161,161,161,167,169};
    internal static byte[] ReadPak(string path){
        byte[] pak=File.ReadAllBytes(path);
        for(int i=0;i<MedalAt.Length;i++)pak[MedalAt[i]]=MedalOld[i];
        return pak;
    }
    internal const int NewSize = 357862185;
    internal const string NewHash = "0111b72837929af106257725df3a5c2a07dbeef8ee17d15cd5d9c9bd6cfed79c";
    internal const int DeltaSize = 43210961;
    internal const string DeltaHash = "e0cb94f749e2a07421d516c0b6a24d7eafc5cab6040184e0c699dcd5a77e346b";
 internal static void Build(string oldBase, string delta, string output) {
  Build(oldBase,delta,output,Path.Combine(Path.GetDirectoryName(Path.GetFullPath(delta)), "patch104.pak"));
 }
 internal static void Build(string oldBase, string delta, string output, string pakPath) {
        var buffer=new byte[65536];
        using(var source=File.OpenRead(oldBase))
  using(Stream pak=new MemoryStream(ReadPak(pakPath)))
        using(var data=File.OpenRead(delta))
        using(var zip=new GZipStream(data,CompressionMode.Decompress))
        using(var r=new BinaryReader(zip))
        using(var target=new FileStream(output,FileMode.CreateNew,FileAccess.Write,FileShare.None)){
            if(r.ReadInt32()!=0x35304453)throw new InvalidDataException("Invalid Steel HD delta.");
            while(target.Position<NewSize) {
                int op=r.ReadByte(), offset=r.ReadInt32(), count=r.ReadInt32();
                if(count<=0 || count>NewSize-target.Position || offset<0 || op>2)
                    throw new InvalidDataException("Invalid Steel HD block.");
                Stream input=zip;
                if(op!=0) {
                    input=op==1?(Stream)source:pak;
                    if(count>input.Length-offset)throw new InvalidDataException("Missing Steel HD data.");
                    input.Position=offset;
                }
                while(count>0){
                    int n=input.Read(buffer,0,Math.Min(buffer.Length,count));
                    if(n==0)throw new EndOfStreamException();
                    target.Write(buffer,0,n);
                    count-=n;
                }
            }
            if(r.BaseStream.ReadByte()!=-1)throw new InvalidDataException("Unexpected Steel HD data.");
        }
    }
}

