Attribute VB_Name = "LibreStatsUI"
Option Explicit
Private Declare PtrSafe Function GetWindowThreadProcessId Lib "user32" (ByVal hwnd As LongPtr, ByRef pid As Long) As Long

Private Function quoted(ByVal s As String) As String
    If InStr(s, Chr(34)) > 0 Then Err.Raise 5, , "Retirez les guillemets du nom de la feuille."
    quoted = Chr(34) & s & Chr(34)
End Function

Public Sub WardClick(ByVal control As IRibbonControl)
    Dim data As Range, pid As Long, py As String, script As String, cmd As String
    On Error GoTo problem
    If TypeName(Selection) <> "Range" Then
        MsgBox "Choisissez une plage de cellules.", vbInformation
        Exit Sub
    End If
    On Error Resume Next
    Set data = Application.InputBox("Titres, identifiants puis variables", "LibreStats - Ward", Selection.Address, Type:=8)
    On Error GoTo problem
    If data Is Nothing Then Exit Sub
    If data.Areas.Count <> 1 Then
        MsgBox "Selectionnez un seul rectangle.", vbInformation
        Exit Sub
    End If
    py = Environ$("LOCALAPPDATA") & "\LibreStats\Excel-alpha5\Scripts\python.exe"
    script = ThisWorkbook.Path & "\ward.py"
    If Dir$(py) = "" Or Dir$(script) = "" Then
        MsgBox "Gardez le complement avec ward.py et lancez LibreStats.cmd une premiere fois.", vbExclamation
        Exit Sub
    End If
    GetWindowThreadProcessId Application.hwnd, pid
    cmd = quoted(py) & " -I " & quoted(script) & " " & CStr(pid)
    cmd = cmd & " " & quoted(data.Parent.Parent.Name) & " " & quoted(data.Parent.Name) & " " & data.Address
    Shell cmd, vbNormalFocus
    Exit Sub
problem:
    MsgBox Err.Description, vbExclamation, "LibreStats"
End Sub
