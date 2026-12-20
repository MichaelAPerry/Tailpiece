using System;
using System.Linq;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Input;
using System.Windows.Media.Imaging;

internal partial class Desk {
    MenuItem focusItem;
    void SetupEditing(){
        using(var stream=Resource("Tailpiece.ico"))
            window.Icon=new IconBitmapDecoder(stream,BitmapCreateOptions.None,BitmapCacheOption.OnLoad)
                .Frames.OrderBy(f=>Math.Abs(f.PixelWidth-32)).First();
        var menu=Get<MenuItem>("Editing");
        foreach(var command in new[]{ApplicationCommands.Undo,ApplicationCommands.Redo,
                ApplicationCommands.Cut,ApplicationCommands.Copy,ApplicationCommands.Paste,ApplicationCommands.SelectAll})
            menu.Items.Add(new MenuItem{Header=command.Text,Command=command,CommandTarget=body});
        menu.Items.Add(new Separator());
        var find=new MenuItem{Header="Find and replace",InputGestureText="Ctrl+H"};
        find.Click+=(s,e)=>OpenFind();
        menu.Items.Add(find);
        var spelling=new MenuItem{Header="Check spelling",IsCheckable=true};
        spelling.Click+=(s,e)=>Guard(()=>body.SpellCheck.IsEnabled=spelling.IsChecked);
        menu.Items.Add(spelling);
        focusItem=new MenuItem{Header="Focus mode",InputGestureText="F11"};
        focusItem.Click+=(s,e)=>FocusMode();
        menu.Items.Add(focusItem);
        Click("FindNext",FindNext);
        Click("Substitute",ReplaceOne);
        Click("Dismiss",CloseFind);
        Get<WrapPanel>("FindBar").PreviewKeyDown+=(s,e)=>{
            if(e.Key==Key.Enter){FindNext();e.Handled=true;}
        };
        Get<TextBox>("Needle").TextChanged+=(s,e)=>Get<TextBlock>("FindNote").Text="";
    }
    void FocusMode(){
        var sidebar=Get<ScrollViewer>("Sidebar");
        bool hide=sidebar.Visibility==Visibility.Visible;
        sidebar.Visibility=Visible(!hide);
        focusItem.IsChecked=hide;
        if(!proof)body.Focus();
    }
    void OpenFind(){
        if(proof)Toggle();
        Get<WrapPanel>("FindBar").Visibility=Visibility.Visible;
        var needle=Get<TextBox>("Needle");
        if(body.SelectionLength>0 && !body.SelectedText.Contains("\n"))needle.Text=body.SelectedText;
        needle.Focus();needle.SelectAll();
    }
    void CloseFind(){
        Get<WrapPanel>("FindBar").Visibility=Visibility.Collapsed;
        Get<TextBlock>("FindNote").Text="";
        body.Focus();
    }
    void FindNext(){
        string query=Get<TextBox>("Needle").Text;
        if(query.Length==0)return;
        int pos=body.Text.IndexOf(query,body.SelectionStart+body.SelectionLength,StringComparison.OrdinalIgnoreCase);
        if(pos<0)pos=body.Text.IndexOf(query,StringComparison.OrdinalIgnoreCase);
        Get<TextBlock>("FindNote").Text=pos<0?"No match":"";
        if(pos<0)return;
        body.Select(pos,query.Length);
        if(body.IsVisible){
            body.UpdateLayout();
            var rect=body.GetRectFromCharacterIndex(pos);
            if(!rect.IsEmpty)body.BringIntoView(rect);
        }
    }
    void ReplaceOne(){
        string query=Get<TextBox>("Needle").Text;
        if(query.Length>0 && String.Equals(body.SelectedText,query,StringComparison.OrdinalIgnoreCase)){
            body.SelectedText=Get<TextBox>("Replacement").Text;
            body.Select(body.SelectionStart+body.SelectionLength,0);
        }
        FindNext();
    }
}
