using System;using System.IO;using System.Collections.Generic;
// usage: aklzc d in out   |  aklzc dirdec srcdir dstdir (decompress all AKLZ files recursively, copy others' path list)
class P{
static byte[] Dec(byte[] b){int n=(b[12]<<24)|(b[13]<<16)|(b[14]<<8)|b[15];var o=new byte[n];var w=new byte[4096];int wp=0xfee,p=16,q=0;
while(q<n){int f=b[p++];for(int k=0;k<8&&q<n;k++){if(((f>>k)&1)!=0){byte c=b[p++];o[q++]=c;w[wp]=c;wp=(wp+1)&0xfff;}else{int a=b[p],c=b[p+1];p+=2;int off=a|((c&0xf0)<<4),l=(c&15)+3;for(int i=0;i<l&&q<n;i++){byte x=w[(off+i)&0xfff];o[q++]=x;w[wp]=x;wp=(wp+1)&0xfff;}}}}return o;}

static byte[] Enc(byte[] d){var o=new MemoryStream();o.Write(new byte[]{0x41,0x4b,0x4c,0x5a,0x7e,0x3f,0x51,0x64,0x3d,0xcc,0xcc,0xcd});int n=d.Length;o.WriteByte((byte)(n>>24));o.WriteByte((byte)(n>>16));o.WriteByte((byte)(n>>8));o.WriteByte((byte)n);
 // window semantics: position p in output maps to ring index (0xfee+p)&0xfff; initial ring zeros
 var head=new int[65536];var prev=new int[n+1];for(int i=0;i<65536;i++)head[i]=-1;
 int pos=0;var buf=new List<byte>(17);
 while(pos<n){int flag=0;buf.Clear();
  for(int k=0;k<8&&pos<n;k++){int bl=0,bo=0;
   if(pos+2<n){int h=(d[pos]<<8)^(d[pos+1]<<4)^d[pos+2];h&=0xffff;int c=head[h];int tries=0;
    while(c>=0&&pos-c<4096-18&&tries<256){int l=0;while(l<18&&pos+l<n&&d[c+l]==d[pos+l])l++;if(l>bl){bl=l;bo=c;if(l==18)break;}c=prev[c];tries++;}}
   // zero-run from initial window (before start)
   if(pos<4078 && bl<18){int z=0;while(z<18&&pos+z<n&&d[pos+z]==0)z++; if(z>bl && z>=3){ /* use ring index 0 area that is still zero: indexes not yet written */ int ri=((0xfee+pos)+18)&0xfff; /* safe zone ahead of write pointer */ if(pos+18+18<4078){bl=z;bo=-1-ri;} } }
   int adv;
   if(bl>=3){int ri=bo<0?(-1-bo):((0xfee+bo)&0xfff);buf.Add((byte)(ri&0xff));buf.Add((byte)(((ri>>4)&0xf0)|(bl-3)));adv=bl;}
   else{flag|=1<<k;buf.Add(d[pos]);adv=1;}
   for(int a=0;a<adv;a++){if(pos+2<n){int h=((d[pos]<<8)^(d[pos+1]<<4)^d[pos+2])&0xffff;prev[pos]=head[h];head[h]=pos;}pos++;}
  }
  o.WriteByte((byte)flag);foreach(var x in buf)o.WriteByte(x);}
 return o.ToArray();}

static bool Is(byte[] b){return b.Length>16&&b[0]=='A'&&b[1]=='K'&&b[2]=='L'&&b[3]=='Z';}
static void Main(string[] a){
 if(a[0]=="e"){File.WriteAllBytes(a[2],Enc(File.ReadAllBytes(a[1])));return;}
 if(a[0]=="t"){var b=File.ReadAllBytes(a[1]);var x=Dec(b);var y=Enc(x);var z=Dec(y);bool ok=z.Length==x.Length;for(int i=0;ok&&i<x.Length;i++)ok=x[i]==z[i];Console.WriteLine($"{b.Length} {y.Length} {ok}");return;}
 if(a[0]=="d"){File.WriteAllBytes(a[2],Dec(File.ReadAllBytes(a[1])));return;}
 if(a[0]=="dirdec"){foreach(var f in Directory.GetFiles(a[1],"*",SearchOption.AllDirectories)){var b=File.ReadAllBytes(f);if(!Is(b))continue;var r=Path.GetRelativePath(a[1],f);var d=Path.Combine(a[2],r);Directory.CreateDirectory(Path.GetDirectoryName(d));File.WriteAllBytes(d,Dec(b));}}
}}
