using System;
using System.Collections.Generic;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Text.RegularExpressions;
using System.Windows.Media;
using System.Windows.Media.Imaging;

internal sealed class Illustration {
    public string Id, Title, Artist, Tags, Museum, Source, Flags, Entry;
    public int Rank, Width;
    public HashSet<string> Main, Keywords;
    public string Description {
        get { return String.Join("\n", new[]{Title, Artist, Museum, Id, Flags}.Where(s=>s.Length>0)); }
    }
}

internal sealed class Library : IDisposable {
    readonly ZipArchive zip;
    readonly Dictionary<string,BitmapSource> pictures=new Dictionary<string,BitmapSource>();
    public readonly List<Illustration> All = new List<Illustration>();
    static readonly Regex Words = new Regex(@"[\p{L}\d]+", RegexOptions.Compiled);
    static readonly HashSet<string> Ignore = Tokens("the and you for dear with our have has were they are your that this would about there from into what when who here will how her his she him their them date like good can may had some was been more out still very could just know write letter");
    static readonly string[] Families = {
        "winter snow snowy frosty skating christmas december sleigh frost",
        "sea coast beach ocean coastal waves shore seascape tide",
        "harbor harbour ships sailing wharf sailboat yacht boat port",
        "lighthouse beacon", "wood forest tree woodland", "brook stream creek river",
        "garden rose flowers blossom floral botanical", "mountain hills valley peaks",
        "town village street city cityscape", "home house cottage farmhouse",
        "lake pond water", "horse horses riding pony", "bird swan heron duck eagle gull",
        "dog puppy hound", "cat kitten", "farm farming barn countryside rural",
        "spring blossoms", "sunset evening twilight dusk", "dawn sunrise morning",
        "train railway railroad locomotive", "autumn fall leaves", "night moon moonlight"
    };
    static readonly List<HashSet<string>> Related = Families.Select(Tokens).ToList();

    public Library(string path) {
        zip=ZipFile.OpenRead(path);
        using(var reader=new StreamReader(zip.GetEntry("index.tsv").Open())) {
            string line;
            while((line=reader.ReadLine())!=null) {
                var f=line.Split('\t');
                var a=new Illustration {Id=f[0], Title=f[1], Artist=f[2], Tags=f[3], Museum=f[4],
                    Source=f[5], Flags=f[6], Rank=int.Parse(f[7]), Width=int.Parse(f[8]), Entry=All.Count.ToString()};
                a.Main=Tokens(a.Title+" "+a.Tags);
                a.Keywords=new HashSet<string>(a.Main);
                a.Keywords.UnionWith(Tokens(a.Artist+" "+a.Id+" "+a.Museum));
                All.Add(a);
            }
        }
    }
    public void Dispose(){zip.Dispose();}
    static HashSet<string> Tokens(string s){
        var t=new HashSet<string>();
        foreach(Match match in Words.Matches(s.ToLowerInvariant())){
            string w=match.Value;
            if(w.Length>3 && w.EndsWith("s") && !w.EndsWith("ss")) w=w.Substring(0,w.Length-1);
            t.Add(w);
        }
        return t;
    }
    static HashSet<string> Expand(HashSet<string> keys){
        var output=new HashSet<string>();
        foreach(var group in Related) if(keys.Overlaps(group)) output.UnionWith(group);
        output.ExceptWith(keys);
        return output;
    }

    public List<Illustration> Find(string query,string text,string theme) {
        bool explicitSearch=!String.IsNullOrWhiteSpace(query);
        var words=Tokens(explicitSearch ? query : text);
        if(!explicitSearch) words.RemoveWhere(w=>w.Length<3 || Ignore.Contains(w));
        var other=Expand(words);
        var topic=Tokens(theme);
        var similar=Expand(topic);
        var scores=new List<KeyValuePair<Illustration,int>>();
        foreach(var a in All){
            int score=a.Rank==2?18:a.Rank==1?5:0;
            if(explicitSearch){
                if(a.Id.Equals(query.Trim(),StringComparison.OrdinalIgnoreCase)) score+=1000;
                else if(words.Count>0 && words.IsSubsetOf(a.Keywords))
                    score+=words.IsSubsetOf(a.Main)?80:50;
                else if(words.Count==1 && other.Overlaps(a.Main))score+=10;
                else continue;
            } else {
                score+=a.Main.Count(words.Contains)*37 + Math.Min(3,a.Main.Count(other.Contains))*9;
                score+=a.Main.Count(topic.Contains)*15 + Math.Min(3,a.Main.Count(similar.Contains))*4;
                if(a.Rank==2 && topic.Overlaps(a.Main))score+=22;
                if(a.Rank==0)score=Math.Min(score,17);
            }
            scores.Add(new KeyValuePair<Illustration,int>(a,score));
        }
        return scores.OrderByDescending(p=>p.Value).Select(p=>p.Key).ToList();
    }

    public BitmapSource Picture(Illustration a) {
        BitmapSource cached;
        if(pictures.TryGetValue(a.Id,out cached))return cached;
        using(var b=new MemoryStream()) {
            using(var input=zip.GetEntry(a.Entry).Open())input.CopyTo(b);
            var cells=b.ToArray();
            if(a.Width<1 || cells.Length==0 || cells.Length%a.Width!=0)throw new InvalidDataException(a.Title);
            byte[] shades={255,191,127,63,0};
            for(int i=0;i<cells.Length;i++) cells[i]=shades[cells[i]];
            // A printed character cell is twice as tall as it is wide.
            var pixels=new byte[cells.Length*2];
            for(int row=0;row<pixels.Length/a.Width;row++)
                Buffer.BlockCopy(cells,(row/2)*a.Width,pixels,row*a.Width,a.Width);
            var image=BitmapSource.Create(a.Width,pixels.Length/a.Width,96,96,PixelFormats.Gray8,null,pixels,a.Width);
            image.Freeze();
            if(pictures.Count>=36)pictures.Clear();
            pictures.Add(a.Id,image);
            return image;
        }
    }
}
