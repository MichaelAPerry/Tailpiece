using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Text;
using System.Web.Script.Serialization;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Input;
using System.Windows.Markup;
using System.Windows.Media;
using System.Windows.Media.Imaging;
using System.Windows.Threading;
using Microsoft.Win32;

internal partial class Desk {
    static readonly string Home=AppDomain.CurrentDomain.BaseDirectory;
    static readonly string Letters=Path.Combine(Home,"Letters");
    static readonly JavaScriptSerializer Json=new JavaScriptSerializer();
    readonly Library library;
    readonly Window window;
    readonly TextBox body,date,search;
    readonly ComboBox occasion;
    readonly List<string[]> guides=new List<string[]>();
    readonly DispatcherTimer timer=new DispatcherTimer {Interval=TimeSpan.FromMilliseconds(430)};
    List<Illustration> results=new List<Illustration>();
    Illustration selected;
    BitmapSource picture;
    string path;
    int offset;
    bool loading,dirty,proof;
    T Get<T>(string id) where T:class {return (T)window.FindName(id);}
    void Click(string name,Action a){Get<Button>(name).Click+=(s,e)=>Guard(a);}
    void Guard(Action a){
        try{a();}catch(Exception ex){MessageBox.Show(window,ex.Message,"Tailpiece",MessageBoxButton.OK,MessageBoxImage.Warning);}
    }
    static Stream Resource(string name){return Assembly.GetExecutingAssembly().GetManifestResourceStream(name);}
    [STAThread] public static int Main(string[] args) {
        bool test=args.Length>0 && args[0]=="--check";
        try {
            var app=new Application();
            using(var lib=new Library(Path.Combine(Home,"Artwork.tpa"))){
                var desk=new Desk(lib);
                if(test){desk.Check();return 0;}
                var work=SystemParameters.WorkArea;
                desk.window.Height=Math.Min(work.Height-12,desk.window.Height);
                desk.window.Width=Math.Min(work.Width-12,desk.window.Width);
                app.Run(desk.window);
            }
            return 0;
        } catch(Exception ex){
            if(test)File.WriteAllText(Path.Combine(Home,"check.log"),ex.ToString());
            else MessageBox.Show("Could not open Tailpiece. Keep Artwork.tpa beside Tailpiece.exe.\n\n"+ex.Message,"Tailpiece");
            return 1;
        }
    }
    Desk(Library lib){
        library=lib;
        using(var s=Resource("Desk.xaml"))window=(Window)XamlReader.Load(s);
        body=Get<TextBox>("Body");date=Get<TextBox>("Date"); search=Get<TextBox>("Search");
        SetupEditing();
        occasion=Get<ComboBox>("Occasion");
        guides.Add(new[]{"Blank paper","","","",""});
        using(var reader=new StreamReader(Resource("letters.txt"))){
            string line;
            while((line=reader.ReadLine())!=null)guides.Add(line.Split('|'));
        }
        foreach(var fields in guides)occasion.Items.Add(fields[0]);
        timer.Tick+=(s,e)=>Guard(Refresh);
        body.TextChanged+=(s,e)=>Changed(true);
        date.TextChanged+=(s,e)=>Changed(false);
        search.TextChanged+=(s,e)=>{
            Get<TextBlock>("Hint").Visibility=Visible(search.Text=="");
            Get<Button>("Clear").Visibility=Visible(search.Text!="");
            if(!loading)Schedule();
        };
        occasion.SelectionChanged+=(s,e)=>{ ShowPrompts(); Changed(true); };
        Click("New",New);
        Click("Open",Open);
        Click("Save",()=>Save(false));
        Click("SaveAs",()=>Save(true));
        Click("Remove",()=>Choose(null));
        Click("Preview",Toggle);
        Click("Print",Print);
        Click("Clear",()=>{search.Clear();search.Focus();});
        Click("Previous",()=>{offset=Math.Max(0,offset-6);Gallery();});
        Click("Next",()=>{if(offset+6<results.Count)offset+=6;Gallery();});
        Click("Help",Help);
        Get<Image>("Chosen").MouseLeftButtonUp+=(s,e)=>Guard(Toggle);
        window.Closing+=(s,e)=>e.Cancel=!Confirm();
        window.Loaded+=(s,e)=>body.Focus();
        Get<ScrollViewer>("Desk").SizeChanged+=(s,e)=>{if(proof)Fit();};
        window.PreviewKeyDown+=(s,e)=>{
            if(e.Key==Key.F11){FocusMode();e.Handled=true;return;}
            if(e.Key==Key.Escape && Get<WrapPanel>("FindBar").IsVisible){CloseFind();e.Handled=true;return;}
            if(e.Key==Key.Escape && !proof && !Get<ScrollViewer>("Sidebar").IsVisible){FocusMode();e.Handled=true;return;}
            if(e.Key==Key.Escape && proof){Toggle();e.Handled=true;return;}
            if((Keyboard.Modifiers & ModifierKeys.Control)==0)return;
            switch(e.Key){
                case Key.N: Guard(New); break;
                case Key.O: Guard(Open); break;
                case Key.S: Guard(()=>Save(Keyboard.Modifiers.HasFlag(ModifierKeys.Shift))); break;
                case Key.P: Guard(Print); break;
                case Key.H: OpenFind();break;
                case Key.F: if(!Get<ScrollViewer>("Sidebar").IsVisible) FocusMode();
                    search.Focus();search.SelectAll();break;
                default:return;
            }
            e.Handled=true;
        };
        Get<Button>("Clear").Visibility=Visibility.Collapsed;
        Load(new Letter {Date=DateTime.Today.ToString("MMMM d, yyyy"),Text=""},null);
    }
    static Visibility Visible(bool on){return on?Visibility.Visible:Visibility.Collapsed;}
    void Schedule(){timer.Stop();timer.Start();}
    void Changed(bool suggest){
        if(loading)return;
        dirty=true;
        Status();
        if(suggest && (search.Text.Length==0 || proof))Schedule();
        if(proof)Preview();
    }
    void Status(){
        string title=path==null?"Untitled":Path.GetFileNameWithoutExtension(path);
        window.Title=(dirty?"* ":"")+title+" - Tailpiece";
        Get<TextBlock>("Status").Text=title+(dirty?"   •   Unsaved changes":"");
        int n=body.Text.Split((char[])null,StringSplitOptions.RemoveEmptyEntries).Length;
        Get<TextBlock>("Words").Text=n+(n==1?" word":" words");
    }
    void ShowPrompts(){
        var panel=Get<StackPanel>("Prompts");
        panel.Children.Clear();
        if(occasion.SelectedIndex<=0)return;
        foreach(string prompt in guides[occasion.SelectedIndex].Skip(1).Take(3))
            panel.Children.Add(new TextBlock{Text=prompt,TextWrapping=TextWrapping.Wrap,FontSize=14,Margin=new Thickness(1,7,1,1)});
    }
    void Refresh(){
        timer.Stop();offset=0;
        results=library.Find(search.Text,body.Text,guides[occasion.SelectedIndex][4]);
        Gallery();
    }
    void Gallery(){
        var panel=Get<Panel>("Gallery");
        panel.Children.Clear();
        int n=results.Count;
        Get<Button>("Next").IsEnabled=offset+6<n;
        Get<Button>("Previous").IsEnabled=offset>0;
        Get<TextBlock>("Empty").Visibility=Visible(n==0);
        Get<TextBlock>("Matches").Text=String.IsNullOrWhiteSpace(search.Text)?
            ((occasion.SelectedIndex==0 && body.Text.Trim()=="")?"Browse all illustrations":"Suggested first")+
            "   ·   "+n.ToString("N0")+" available":n.ToString("N0")+(n==1?" match":" matches");
        Get<TextBlock>("Range").Text=n==0?"":(offset+1)+"–"+Math.Min(offset+6,n);
        foreach(var art in results.Skip(offset).Take(6)){
            var stack=new StackPanel();
            stack.Children.Add(new Image{Source=library.Picture(art),Height=81,Stretch=Stretch.Uniform});
            stack.Children.Add(new TextBlock{Text=art.Title,FontSize=12,TextTrimming=TextTrimming.CharacterEllipsis,Margin=new Thickness(0,4,0,0)});
            var button=new Button{Content=stack,Tag=art,Padding=new Thickness(5),Margin=new Thickness(2),
                Background=art==selected?Brushes.PowderBlue:Brushes.White,ToolTip=new TextBlock{Text=art.Description,MaxWidth=390,TextWrapping=TextWrapping.Wrap}};
            button.Click+=(s,e)=>Guard(()=>Choose(art));
            panel.Children.Add(button);
        }
    }
    void Choose(Illustration a){
        picture=a==null?null:library.Picture(a);
        selected=a;
        var img=Get<Image>("Chosen");
        img.Source=picture;img.Visibility=Visible(a!=null);
        Get<Button>("Remove").Visibility=Visible(a!=null);
        Get<TextBlock>("Credit").Text=a==null?"":a.Description;
        if(!loading){
            Gallery();
            Changed(false);
            var desk=Get<ScrollViewer>("Desk");
            desk.UpdateLayout();
            if(a!=null)desk.ScrollToBottom();
        }
    }
    Letter Current(){
        return new Letter{Text=body.Text,Date=date.Text,Occasion=guides[occasion.SelectedIndex][0],Art=selected==null?null:selected.Id};
    }
    void Load(Letter l,string filename){
        var art=library.All.FirstOrDefault(a=>a.Id==l.Art);
        if(!String.IsNullOrEmpty(l.Art) && art==null)throw new InvalidDataException("This letter needs an illustration missing from the current library.");
        loading=true;
        try{
            if(proof)Toggle();
            occasion.SelectedIndex=Math.Max(0,guides.FindIndex(g=>g[0]==l.Occasion));
            search.Clear();body.Text=l.Text;date.Text=l.Date;
            body.IsUndoEnabled=date.IsUndoEnabled=false;body.IsUndoEnabled=date.IsUndoEnabled=true;
            Choose(art);
            path=filename;dirty=false;
            Refresh();Status();
            Get<ScrollViewer>("Desk").ScrollToTop();Get<ScrollViewer>("Sidebar").ScrollToTop();
            body.Focus();
        } finally {loading=false;}
    }
    bool Confirm(){
        if(!dirty)return true;
        var answer=MessageBox.Show(window,"Save changes to this letter?","Tailpiece",MessageBoxButton.YesNoCancel,MessageBoxImage.Question);
        if(answer!=MessageBoxResult.Yes)return answer==MessageBoxResult.No;
        bool ok=false;Guard(()=>ok=Save(false));return ok;
    }
    void New(){if(Confirm())Load(new Letter{Date=DateTime.Today.ToString("MMMM d, yyyy"),Text=""},null);}
    void Open(){
        if(!Confirm())return;
        var dlg=new OpenFileDialog{InitialDirectory=Letters,Filter="Letters and text|*.letter;*.txt"};
        if(dlg.ShowDialog(window)!=true)return;
        string content=File.ReadAllText(dlg.FileName);
        if(dlg.FileName.EndsWith(".txt",StringComparison.OrdinalIgnoreCase)){
            Load(new Letter{Date="",Text=content},null);Changed(false);
        } else {
            var l=Json.Deserialize<Letter>(content);
            if(l==null || l.Text==null)throw new InvalidDataException("This file does not contain a letter.");
            Load(l,dlg.FileName);
        }
    }
    static void Write(string file,Letter l){
        string temp=file+"."+Guid.NewGuid().ToString("N")+".tmp";
        File.WriteAllText(temp,Json.Serialize(l),new UTF8Encoding(false));
        if(File.Exists(file))File.Replace(temp,file,null,true);
        else File.Move(temp,file);
    }
    bool Save(bool copy){
        string file=path;
        if(copy || file==null){
            var dlg=new SaveFileDialog{InitialDirectory=Letters,Filter="Tailpiece letter|*.letter",DefaultExt=".letter",AddExtension=true};
            if(dlg.ShowDialog(window)!=true)return false;
            file=dlg.FileName;
        }
        Write(file,Current());path=file;dirty=false;Status();if(proof)Preview();return true;
    }
    void Toggle(){
        CloseFind();
        proof=!proof;
        Get<MenuItem>("Editing").IsEnabled=!proof;
        Get<Border>("Paper").Visibility=Visible(!proof);
        Get<StackPanel>("Proofs").Visibility=Visible(proof);
        Get<Button>("Preview").Content=proof?"Back":"Pre_view";
        if(proof) Preview();else{Status();body.Focus();}
        Get<ScrollViewer>("Desk").ScrollToTop();
    }
    void Fit(){
        double height=Get<ScrollViewer>("Desk").ActualHeight;
        foreach(Viewbox box in Get<StackPanel>("Proofs").Children)
            box.MaxHeight=Math.Max(350,height-68);
    }
    void Preview(){
        var panel=Get<StackPanel>("Proofs");
        panel.Children.Clear();
        var pages=Pages.Compose(Current(),picture);
        foreach(var page in pages)panel.Children.Add(new Viewbox{Child=page,Stretch=Stretch.Uniform,MaxWidth=816,Margin=new Thickness(0,0,0,18)});
        Fit();
        Get<TextBlock>("Words").Text=pages.Count+(pages.Count==1?" page":" pages")+"   ·   US Letter";
    }
    void Print(){
        var d=new PrintDialog();
        if(d.ShowDialog()!=true)return;
        double w=d.PrintableAreaWidth,h=d.PrintableAreaHeight;
        if(w<=0 || h<=0)throw new InvalidOperationException("Check the paper settings on your printer.");
        var document=Pages.Document(Pages.Compose(Current(),picture),w,h);
        d.PrintDocument(document.DocumentPaginator,"Tailpiece letter");
    }
    void Help(){
        MessageBox.Show(window,
          "Choose Blank paper to write freely, or choose an occasion in Letter guide. Only your date, your words and the illustration you select appear on paper. Clear the date to leave it out.\n\n"+
          "Start with the person. What made you think of them today? Give one detail only you would know. If you’re replying, reread their letter for questions you might have missed. Read your own letter once as if it had come to you.\n\n"+
          "Choose an illustration to see it on the sheet. Search by subject, title, artist or ID. Preview shows where the pages break. Use Print to choose your printer or Microsoft Print to PDF.\n\n"+
          "The guides draw on Mary Owens Crowther’s How to Write Letters, Emily Post’s Etiquette, and Lewis Carroll’s Eight or Nine Wise Words About Letter-Writing." + (occasion.SelectedIndex>0 ? "\n\nSource for this guide — " + guides[occasion.SelectedIndex][5] : ""),
          "A guide to correspondence");
    }
}
