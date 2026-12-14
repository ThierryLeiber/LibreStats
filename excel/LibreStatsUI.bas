Attribute VB_Name = "LibreStatsUI"
Option Explicit
Private Declare PtrSafe Function GetWindowThreadProcessId Lib "user32" (ByVal hwnd As LongPtr, ByRef pid As Long) As Long

Private Function quoted(ByVal s As String) As String
    If InStr(s, Chr(34)) > 0 Then Err.Raise 5, , "Retirez les guillemets du nom de la feuille."
    quoted = Chr(34) & s & Chr(34)
End Function

Public Sub AnalyseClick(ByVal control As IRibbonControl)
    Dim data As Range, pid As Long, py As String, script As String, cmd As String
    On Error GoTo problem
    If TypeName(Selection) <> "Range" Then
        MsgBox "Choisissez une plage de cellules.", vbInformation
        Exit Sub
    End If
    Set data = Selection
    If data.Areas.Count <> 1 Then
        MsgBox "Selectionnez un seul rectangle.", vbInformation
        Exit Sub
    End If
    py = Environ$("LOCALAPPDATA") & "\LibreStats\Excel-alpha5\Scripts\pythonw.exe"
    script = ThisWorkbook.Path & "\start.py"
    If Dir$(py) = "" Or Dir$(script) = "" Then
        MsgBox "Gardez le complement avec start.py et lancez LibreStats.cmd une premiere fois.", vbExclamation
        Exit Sub
    End If
    GetWindowThreadProcessId Application.hwnd, pid
    cmd = quoted(py) & " -I " & quoted(script) & " " & CStr(pid)
    cmd = cmd & " " & quoted(data.Parent.Parent.Name) & " " & quoted(data.Parent.Name) & " " & data.Address & " " & control.Id
    Shell cmd, vbNormalFocus
    Exit Sub
problem:
    MsgBox Err.Description, vbExclamation, "LibreStats"
End Sub
