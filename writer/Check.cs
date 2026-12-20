using System;
using System.IO;
using System.Linq;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Media;
using System.Windows.Media.Imaging;

internal partial class Desk {
    void Snapshot(string name){
        var root=(FrameworkElement)window.Content;
        root.Measure(new Size(1230,965));
        root.Arrange(new Rect(0,0,1230,965));
        root.UpdateLayout();
        var b=new RenderTargetBitmap(1230,965,96,96,PixelFormats.Pbgra32);
        b.Render(root);
        var p=new PngBitmapEncoder();p.Frames.Add(BitmapFrame.Create(b));
        using(var file=File.Create(Path.Combine(Home,name+".png")))p.Save(file);
    }
    static void Verify(bool ok,string error){if(!ok)throw new Exception(error);}
    void Check(){
        var type=library.All;
        Verify(type.Select(a=>a.Id).Distinct().Count()==type.Count,"duplicate IDs");
        Verify(library.Find("lighthouse","","").First().Main.Contains("lighthouse") ||
            library.Find("lighthouse","","").First().Main.Contains("beacon"),"search lighthouse");
        Verify(library.Find("","The snow covered the village.", "").First().Main.Overlaps(new[]{"winter","village","snow"}),"body relevance");
        Verify(library.Find("","","christmas snow winter sleigh").First().Main.Overlaps(new[]{"christma","winter","snow","sleigh"}),"guide relevance");
        Verify(guides.Count==13 && guides.Skip(1).All(g=>g.Length==6),"guides");
        Snapshot("blank");
        Verify(window.Icon!=null,"application icon");
        FocusMode(); Verify(Get<ScrollViewer>("Sidebar").Visibility==Visibility.Collapsed,"focus"); FocusMode();
        body.Text="One two one";body.Select(0,0);OpenFind();
        Get<TextBox>("Needle").Text="one";Get<TextBox>("Replacement").Text="Three";
        FindNext();ReplaceOne();Verify(body.Text=="Three two one" && body.SelectionStart==10,"replace");
        body.Undo();Verify(body.Text=="One two one","undo");CloseFind();
        occasion.SelectedIndex=guides.FindIndex(g=>g[0]=="Replying to a letter");
        date.Text="August 16, 2026";
        body.Text="Dear Ruth,\r\n\r\nI took the binoculars down to the pier this morning.\r\n\r\nFor years I thought the same gull sat on the last post every day. Today I watched three of them take turns.\r\n\r\nCome down on Sunday. I’ll bring the coffee.\r\n\r\nLove,\r\nSam";
        search.Text="gull";
        Refresh();
        Verify(results.Count>0,"suggestions");
        Choose(library.All.First(a=>a.Id=="CHSDM-553BBD3874CA2-000001"));
        Get<ScrollViewer>("Desk").ScrollToTop();
        Snapshot("guided");
        var docs=Environment.GetEnvironmentVariable("TAILPIECE_SCREENSHOT_DIR");
        if(!String.IsNullOrEmpty(docs)) Snapshot(Path.Combine(docs,"desk"));
        Toggle(); Snapshot("preview");
        var original=Current();
        string file=Path.Combine(Home,"test-"+Guid.NewGuid()+".letter");
        Write(file,original);Write(file,original);
        Load(Json.Deserialize<Letter>(File.ReadAllText(file)),file);
        Verify(Json.Serialize(original)==Json.Serialize(Current()),"roundtrip");
        var old=Current(); old.Occasion="Retirement"; Load(old,file);
        Verify(occasion.SelectedIndex==0 && Current().Text==old.Text && Current().Date==old.Date && Current().Art==old.Art,"retired guide");
        Load(original,file);
        Verify(library.Find("CHSDM-553BBD3874CA2-000001","","").First()==selected,"search");
        Verify(library.Find("zzzzzzzzzz","","").Count==0,"empty results");
        var a1=Pages.Compose(Current(),picture);
        Verify(a1.Count==1 && a1[0].Children.OfType<Image>().Count()==1,"single");
        var doc=Pages.Document(a1,816,1056);
        Verify(doc.DocumentPaginator.GetPage(0).Visual!=null,"paginator");
        using(var xps=new System.Windows.Xps.Packaging.XpsDocument(Path.Combine(Home,"proof-"+Guid.NewGuid()+".xps"),FileAccess.ReadWrite))
            System.Windows.Xps.Packaging.XpsDocument.CreateXpsDocumentWriter(xps).Write(doc.DocumentPaginator);
        body.Text=String.Join("\r\n",Enumerable.Range(1,118).Select(n=>"Line "+n));
        var pages=Pages.Compose(Current(),picture);
        Verify(pages.Count>2 && pages.Last().Children.OfType<Image>().Any() &&
            !pages.First().Children.OfType<Image>().Any(),"multi");
        Verify(pages.Sum(p=>p.Children.OfType<TextBlock>().Count())==119,"text loss");
        Verify(String.Concat(Pages.Wrap(new string('a',290))).Length==290,"long word");
        var multi=Pages.Document(pages,816,1056);
        using(var xps=new System.Windows.Xps.Packaging.XpsDocument(Path.Combine(Home,"multi-"+Guid.NewGuid()+".xps"),FileAccess.ReadWrite))
            System.Windows.Xps.Packaging.XpsDocument.CreateXpsDocumentWriter(xps).Write(multi.DocumentPaginator);
        Verify(picture.PixelHeight==310 && picture.PixelWidth==480,"cell ratio");
        Snapshot("long");
        Verify(body.ActualHeight>1800,"editor layout");
        Choose(null);Verify(picture==null,"remove");
        for(int i=0;i<guides.Count;i++){
            occasion.SelectedIndex=i;
            Verify(Get<StackPanel>("Prompts").Children.Count==(i==0?0:3),"guide prompts");
        }
        search.Text="Yosemite"; Refresh();
        Verify(results.Count>0 && results[0].Keywords.Contains("yosemite"),"explicit search");
        Get<Button>("Clear").RaiseEvent(new RoutedEventArgs(Button.ClickEvent));
        Verify(search.Text=="","clear search");
        File.WriteAllText(Path.Combine(Home,"check.log"),"PASS "+library.All.Count+" illustrations");
    }
}
