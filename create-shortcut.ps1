# Run once to place a CareGuard shortcut on the desktop.
$shell    = New-Object -ComObject WScript.Shell
$desktop  = [System.Environment]::GetFolderPath('Desktop')
$lnk      = $shell.CreateShortcut("$desktop\CareGuard.lnk")

$lnk.TargetPath       = "D:\CareGuard\CareGuard.bat"
$lnk.WorkingDirectory = "D:\CareGuard"
$lnk.Description      = "Launch CareGuard clinical decision support"
$lnk.WindowStyle      = 1   # normal window
$lnk.Save()

Write-Host "Desktop shortcut created: $desktop\CareGuard.lnk" -ForegroundColor Green
