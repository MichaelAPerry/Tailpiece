using System;
using System.Collections.Generic;
using System.Linq;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Documents;
using System.Windows.Markup;
using System.Windows.Media;
using System.Windows.Media.Imaging;

public class Letter {
    public string Date {get;set;}
    public string Text {get;set;}
    public string Occasion {get;set;}
    public string Art {get;set;}
}

internal static class Pages {
    const double W=816,H=1056,Margin=86,Pitch=22;
    const int Capacity=40;
    static readonly FontFamily Face = new FontFamily("Courier New");

    static TextBlock Line(string text) {
        return new TextBlock {Text=text, FontFamily=Face, FontSize=16, Foreground=Brushes.Black};
    }
    public static List<string> Wrap(string text) {
        var lines=new List<string>();
        foreach(string paragraph in text.Replace("\r\n","\n").Replace('\r','\n').Replace("\t","    ").Split('\n')){
            string s=paragraph;
            do {
                int n=Math.Min(s.Length,66);
                while(n>0){
                    if(Char.IsHighSurrogate(s[n-1]) && n<s.Length) n--;
                    var test=Line(s.Substring(0,n));
                    test.Measure(new Size(double.PositiveInfinity, double.PositiveInfinity));
                    if(test.DesiredSize.Width<=W-2*Margin) break;
                    n--;
                }
                if(n<s.Length){
                    int space=s.LastIndexOf(' ',n);
                    if(space>0 && s.Substring(0,space).Trim().Length>0)n=space;
                }
                lines.Add(s.Substring(0,n));
                if(n==s.Length)break;
                s=s.Substring(n+(s[n]==' '?1:0));
            } while(true);
        }
        return lines;
    }

    static void Add(Canvas page,UIElement item,double x,double y) {
        Canvas.SetLeft(item,x);
        Canvas.SetTop(item,y);
        page.Children.Add(item);
    }
    public static List<Canvas> Compose(Letter letter, BitmapSource picture) {
        var pages=new List<Canvas>();
        var lines=Wrap(letter.Text.TrimEnd('\r','\n'));
        int start=0;
        while(start<lines.Count){
            var page=new Canvas { Width=W,Height=H,Background=Brushes.White };
            int header=pages.Count==0 && !String.IsNullOrWhiteSpace(letter.Date)?3:0;
            if(header!=0){
                var date=Line(letter.Date);
                date.Width=W-2*Margin;
                date.TextAlignment=TextAlignment.Right;
                Add(page,date,Margin,Margin);
            }
            int remaining=lines.Count-start;
            int count=Math.Min(remaining, Capacity-header);
            if(remaining-count==1) count--;
            if(picture!=null && remaining<=Capacity-header && remaining>9 && count+header>Capacity-6)
                count=remaining-7;
            if(count<remaining){
                // Prefer a nearby paragraph boundary so a closing stays together.
                for(int n=count-1;n>=count-5 && n>0;n--){
                    if(lines[start+n].Length==0 && n+1<remaining && remaining-n>2){
                        count=n+1;
                        break;
                    }
                }
            }
            for(int i=0;i<count;i++)Add(page,Line(lines[start+i]),Margin,Margin+(header+i)*Pitch);
            start+=count;
            if(start==lines.Count && picture!=null) {
                double available=H-2*Margin-(header+count)*Pitch-30;
                double height=Math.Min(Math.Min(available,432), (W-2*Margin)*picture.Height/picture.Width);
                double width=height*picture.Width/picture.Height;
                var art=new Image { Source=picture, Stretch=Stretch.Fill, Width=width, Height=height };
                RenderOptions.SetBitmapScalingMode(art,BitmapScalingMode.NearestNeighbor);
                Add(page,art,(W-width)/2,H-Margin-height);
            }
            pages.Add(page);
        }
        return pages;
    }
    public static FixedDocument Document(List<Canvas> pages,double width,double height){
        var doc=new FixedDocument();
        doc.DocumentPaginator.PageSize=new Size(width,height);
        double scale=Math.Min(width/W,height/H);
        foreach(var p in pages) {
            p.RenderTransform=new ScaleTransform(scale,scale);
            var sheet=new FixedPage{Width=width,Height=height};
            FixedPage.SetLeft(p,(width-W*scale)/2); FixedPage.SetTop(p,(height-H*scale)/2); sheet.Children.Add(p);
            var content=new PageContent();
            ((IAddChild)content).AddChild(sheet);
            doc.Pages.Add(content);
        }
        return doc;
    }
}
