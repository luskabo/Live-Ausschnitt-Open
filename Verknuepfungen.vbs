Option Explicit
Dim fso, sh, folder, target, icon, desktop, programs, link, q
Set fso = CreateObject("Scripting.FileSystemObject")
Set sh = CreateObject("WScript.Shell")
folder = fso.GetParentFolderName(WScript.ScriptFullName)
target = fso.BuildPath(folder, "LiveAusschnitt.py")
icon = fso.BuildPath(folder, "LiveAusschnitt.ico")
desktop = sh.SpecialFolders("Desktop")
programs = sh.SpecialFolders("Programs")
q = Chr(34)
MakeLink fso.BuildPath(desktop, "Live-Ausschnitt.lnk"), True
MakeLink fso.BuildPath(programs, "Live-Ausschnitt.lnk"), False
WScript.Echo "Verknuepfungen erstellt. Tastenkombination: Strg+Alt+L"
Sub MakeLink(path, useHotkey)
  Set link = sh.CreateShortcut(path)
  link.TargetPath = fso.BuildPath(folder, ".venv\Scripts\pythonw.exe")
  link.Arguments = q & target & q
  link.WorkingDirectory = folder
  link.IconLocation = icon & ",0"
  link.Description = "Live-Ausschnitt - Bildschirmausschnitt auf dem Smartphone"
  If useHotkey Then link.Hotkey = "CTRL+ALT+L"
  link.Save
End Sub
