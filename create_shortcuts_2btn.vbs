Set oWS = WScript.CreateObject("WScript.Shell")

' Bouton 1 - CRÉER
Set oLink1 = oWS.CreateShortcut(oWS.SpecialFolders("Desktop") & "\🎬 CREER VIDEO.lnk")
oLink1.TargetPath = "C:\Users\Onel Bat\Desktop\Aura_Mindset\BTN1_CREER.bat"
oLink1.WorkingDirectory = "C:\Users\Onel Bat\Desktop\Aura_Mindset"
oLink1.WindowStyle = 1
oLink1.Description = "Aura Mindset - Créer une nouvelle vidéo"
oLink1.IconLocation = "C:\Windows\System32\imageres.dll, 14"
oLink1.Save

' Bouton 2 - PUBLIER
Set oLink2 = oWS.CreateShortcut(oWS.SpecialFolders("Desktop") & "\🚀 PUBLIER YOUTUBE.lnk")
oLink2.TargetPath = "C:\Users\Onel Bat\Desktop\Aura_Mindset\BTN2_PUBLIER.bat"
oLink2.WorkingDirectory = "C:\Users\Onel Bat\Desktop\Aura_Mindset"
oLink2.WindowStyle = 1
oLink2.Description = "Aura Mindset - Publier sur YouTube"
oLink2.IconLocation = "C:\Windows\System32\imageres.dll, 176"
oLink2.Save

WScript.Echo "2 boutons crees sur le bureau !"
