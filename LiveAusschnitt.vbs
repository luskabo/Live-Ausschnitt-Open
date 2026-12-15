Option Explicit
Dim fso, sh, folder, py, script, check, q
Set fso = CreateObject("Scripting.FileSystemObject")
Set sh = CreateObject("WScript.Shell")
folder = fso.GetParentFolderName(WScript.ScriptFullName)
py = fso.BuildPath(folder, ".venv\Scripts\pythonw.exe")
script = fso.BuildPath(folder, "LiveAusschnitt.py")
q = Chr(34)
If Not fso.FileExists(py) Or Not fso.FileExists(script) Then
  MsgBox "Bitte zuerst Einrichten.bat ausfuehren.", 48, "Live-Ausschnitt"
  WScript.Quit 1
End If
sh.CurrentDirectory = folder
check = sh.Run(q & py & q & " -c " & q & "import mss, PIL, qrcode, cryptography" & q, 0, True)
If check <> 0 Then
  MsgBox "Python-Pakete fehlen. Bitte Einrichten.bat erneut ausfuehren.", 48, "Live-Ausschnitt"
  WScript.Quit 1
End If
sh.Run q & py & q & " " & q & script & q, 0, False
