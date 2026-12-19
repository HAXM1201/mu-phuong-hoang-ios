#!/usr/bin/env python3
"""
MU Phuong Hoang v4.3 - iOS Head Patcher (MuIos ios-arm64)
Run from inside the cloned xulek/muonline repo root AFTER apply_v43_core.py.
Usage: python3 apply_ios_head.py <assets_dir>
"""
import os
import shutil
import sys

assets_dir = sys.argv[1] if len(sys.argv) > 1 else "../assets"

# 1. Copy Phoenix artwork & iOS AppIcon
shutil.copyfile(os.path.join(assets_dir, "Background.jpg"), "Client.Main/MGContent/Background.jpg")
shutil.copyfile(os.path.join(assets_dir, "PhoenixLogo.png"), "Client.Main/MGContent/PhoenixLogo.png")
shutil.copyfile(os.path.join(assets_dir, "AppIcon.png"), "MuIos/AppIcon.png")
shutil.copyfile(os.path.join(assets_dir, "AppIcon.png"), "MuIos/GameThumbnail.png")

# 2. Configure domain, port, and Classic mobile theme in appsettings.json & MuOnlineSettings.cs
with open("Client.Main/appsettings.json", "r", encoding="utf-8") as f:
    s = f.read()
import re
s = re.sub(r'"ConnectServerHost":\s*"[^"]*"', '"ConnectServerHost": "muphuonghoang.site"', s)
s = re.sub(r'"ConnectServerPort":\s*[0-9]+,', '"ConnectServerPort": 44406,\n    "ConfigSchemaVersion": 31,', s, count=1)
s = s.replace('"Theme": "Modern"', '"Theme": "Classic"')
with open("Client.Main/appsettings.json", "w", encoding="utf-8") as f:
    f.write(s)

with open("Client.Main/Configuration/MuOnlineSettings.cs", "r", encoding="utf-8") as f:
    s = f.read()
s = s.replace('public string Theme { get; set; } = "Modern";', 'public string Theme { get; set; } = "Classic";')
with open("Client.Main/Configuration/MuOnlineSettings.cs", "w", encoding="utf-8") as f:
    f.write(s)

# 3. Create Content.iOS.mgcb from Content.Android.mgcb (OpenGL ES 3.0 shaders + Vietnamese SpriteFonts + PhoenixLogo)
with open("Client.Main/MGContent/Content.Android.mgcb", "r", encoding="utf-8") as f:
    mgcb = f.read()
mgcb_ios = mgcb.replace("/platform:Android", "/platform:iOS")
with open("Client.Main/MGContent/Content.iOS.mgcb", "w", encoding="utf-8") as f:
    f.write(mgcb_ios)
print("[iOS] Generated Client.Main/MGContent/Content.iOS.mgcb")

# 4. LoadScene.cs: Skip ServerConfigScene on iOS too -> go straight to LoginScene
with open("Client.Main/Scenes/LoadScene.cs", "r", encoding="utf-8") as f:
    s = f.read()
s = s.replace(
    "if (OperatingSystem.IsAndroid())\n                nextSceneType = typeof(LoginScene);",
    "if (OperatingSystem.IsAndroid() || OperatingSystem.IsIOS())\n                nextSceneType = typeof(LoginScene);",
    1,
)
with open("Client.Main/Scenes/LoadScene.cs", "w", encoding="utf-8") as f:
    f.write(s)

# 5. ChatInputBoxControl.cs: Avoid auto-opening iOS keyboard on Show() so channel buttons are clickable first
with open("Client.Main/Controls/UI/Game/Chat/ChatInputBoxControl.cs", "r", encoding="utf-8") as f:
    s = f.read()
s = s.replace(
    "if (!OperatingSystem.IsAndroid())",
    "if (!OperatingSystem.IsAndroid() && !OperatingSystem.IsIOS())",
    1,
)
with open("Client.Main/Controls/UI/Game/Chat/ChatInputBoxControl.cs", "w", encoding="utf-8") as f:
    f.write(s)

# 6. MuGame.cs: Apply mobile GPU safety clamps on iOS too + InactiveSleepTime = Zero
with open("Client.Main/MuGame.cs", "r", encoding="utf-8") as f:
    s = f.read()
s = s.replace(
    "if (OperatingSystem.IsAndroid())\n            {\n                Constants.MSAA_SAMPLES = 0;",
    "if (OperatingSystem.IsAndroid() || OperatingSystem.IsIOS())\n            {\n                Constants.MSAA_SAMPLES = 0;",
    1,
)
s = s.replace(
    "else if (OperatingSystem.IsIOS())\n            {\n                _graphics.IsFullScreen = true;\n                _graphics.SynchronizeWithVerticalRetrace = true;\n                IsFixedTimeStep = false;\n                TargetElapsedTime = TimeSpan.FromMilliseconds(16.67);\n            }",
    "else if (OperatingSystem.IsIOS())\n            {\n                _graphics.IsFullScreen = true;\n                _graphics.SupportedOrientations = DisplayOrientation.LandscapeLeft | DisplayOrientation.LandscapeRight;\n                _graphics.SynchronizeWithVerticalRetrace = true;\n                IsFixedTimeStep = false;\n                InactiveSleepTime = TimeSpan.Zero;\n                TargetElapsedTime = TimeSpan.FromMilliseconds(16.67);\n            }",
    1,
)
with open("Client.Main/MuGame.cs", "w", encoding="utf-8") as f:
    f.write(s)

# 6b. TextFieldControl.cs: Disable desktop keyboard polling / Console.CapsLock on iOS too
with open("Client.Main/Controls/UI/TextFieldControl.cs", "r", encoding="utf-8") as f:
    s = f.read()
s = s.replace("#if !ANDROID", "#if !ANDROID && !IOS")
with open("Client.Main/Controls/UI/TextFieldControl.cs", "w", encoding="utf-8") as f:
    f.write(s)

# 6b2. Guard Game.Exit() calls in Diagnostics (obsolete error CS0619 on MonoGame.Framework.iOS)
for diag_file in (
    "Client.Main/Diagnostics/AutoLogin.cs",
    "Client.Main/Diagnostics/StressHarness.cs",
    "Client.Main/Diagnostics/StressHarness.PerformanceSuite.cs",
):
    with open(diag_file, "r", encoding="utf-8") as f:
        ds = f.read()
    ds = ds.replace("game.Exit();", "#if !IOS\n            game.Exit();\n#else\n            { }\n#endif")
    with open(diag_file, "w", encoding="utf-8") as f:
        f.write(ds)

# 6c. Client.Main.csproj: Support net10.0-ios with MonoGame.Framework.iOS & IOS define
with open("Client.Main/Client.Main.csproj", "r", encoding="utf-8") as f:
    s = f.read()
ios_mg_block = """  <ItemGroup Condition="'$(TargetFramework)' == 'net10.0-android'">
    <PackageReference Include="MonoGame.Framework.Android" Version="3.8.6.1">
      <PrivateAssets>all</PrivateAssets>
    </PackageReference>
  </ItemGroup>

  <ItemGroup Condition="'$(TargetFramework)' == 'net10.0-ios'">
    <PackageReference Include="MonoGame.Framework.iOS" Version="3.8.6.1">
      <PrivateAssets>all</PrivateAssets>
    </PackageReference>
    <Using Remove="UIKit" />
    <Using Remove="Foundation" />
    <Using Remove="CoreGraphics" />
  </ItemGroup>

  <PropertyGroup Condition="'$(TargetFramework)' == 'net10.0-ios'">
    <DefineConstants>$(DefineConstants);IOS</DefineConstants>
  </PropertyGroup>"""
s = s.replace(
    """  <ItemGroup Condition="'$(TargetFramework)' == 'net10.0-android'">
    <PackageReference Include="MonoGame.Framework.Android" Version="3.8.6.1">
      <PrivateAssets>all</PrivateAssets>
    </PackageReference>
  </ItemGroup>""",
    ios_mg_block,
    1,
)
s = s.replace(
    "Condition=\"'$(TargetFramework)' != 'net10.0-android' AND '$(MonoGameFramework)' != 'MonoGame.Framework.Native' AND '$(MonoGameFramework)' != 'MonoGame.Framework.WindowsDX'\"",
    "Condition=\"'$(TargetFramework)' != 'net10.0-android' AND '$(TargetFramework)' != 'net10.0-ios' AND '$(MonoGameFramework)' != 'MonoGame.Framework.Native' AND '$(MonoGameFramework)' != 'MonoGame.Framework.WindowsDX'\"",
    1,
)
with open("Client.Main/Client.Main.csproj", "w", encoding="utf-8") as f:
    f.write(s)
print("[iOS] Patched LoadScene, ChatInputBoxControl, MuGame, TextFieldControl, and Client.Main.csproj for iOS parity")

# 7. Create MuIos/IosTextFieldControl.cs (Native iOS Dark-Mode Text Input for Login / Chat / MU Helper)
ios_textfield_cs = r'''using Client.Main;
using Client.Main.Controls.UI;
using Foundation;
using System;
using UIKit;

namespace MuIos
{
    public class IosTextFieldControl : TextFieldControl
    {
        private static volatile bool _isDialogOpen;

        public override void OnFocus()
        {
            base.OnFocus();

            if (_isDialogOpen)
                return;

            _isDialogOpen = true;
            string titleText = string.IsNullOrWhiteSpace(Label) ? "MU Phượng Hoàng" : Label;
            string hintText = string.IsNullOrWhiteSpace(Placeholder) ? "Nhập nội dung..." : Placeholder;
            string initialValue = Value ?? string.Empty;
            bool isPassword = MaskValue;
            bool isChat = !isPassword && titleText.StartsWith("Chat", StringComparison.OrdinalIgnoreCase);
            bool autoSubmit = !isPassword && (isChat || titleText.StartsWith("Thêm", StringComparison.OrdinalIgnoreCase));

            UIApplication.SharedApplication.InvokeOnMainThread(() =>
            {
                try
                {
                    var presenter = GetTopViewController();
                    if (presenter == null)
                    {
                        _isDialogOpen = false;
                        return;
                    }

                    var alert = UIAlertController.Create(titleText, null, UIAlertControllerStyle.Alert);
                    if (UIDevice.CurrentDevice.CheckSystemVersion(13, 0))
                        alert.OverrideUserInterfaceStyle = UIUserInterfaceStyle.Dark;

                    UITextField? textFieldRef = null;
                    alert.AddTextField(tf =>
                    {
                        textFieldRef = tf;
                        tf.Text = initialValue;
                        tf.Placeholder = hintText;
                        tf.SecureTextEntry = isPassword;
                        tf.ReturnKeyType = isChat ? UIReturnKeyType.Send : UIReturnKeyType.Done;
                        tf.ClearButtonMode = UITextFieldViewMode.WhileEditing;
                        tf.AutocorrectionType = UITextAutocorrectionType.No;
                        tf.AutocapitalizationType = isPassword
                            ? UITextAutocapitalizationType.None
                            : UITextAutocapitalizationType.Sentences;
                    });

                    alert.AddAction(UIAlertAction.Create("Hủy", UIAlertActionStyle.Cancel, _ =>
                    {
                        _isDialogOpen = false;
                        MuGame.ScheduleOnMainThread(() => Blur());
                    }));

                    alert.AddAction(UIAlertAction.Create(isChat ? "GỬI" : "XONG", UIAlertActionStyle.Default, _ =>
                    {
                        string entered = textFieldRef?.Text ?? string.Empty;
                        _isDialogOpen = false;
                        MuGame.ScheduleOnMainThread(() =>
                        {
                            Value = entered;
                            MoveCursorToEnd();
                            OnValueChanged();
                            if (autoSubmit && !string.IsNullOrWhiteSpace(entered))
                                OnEnterKeyPressed();
                            else
                                Blur();
                        });
                    }));

                    presenter.PresentViewController(alert, animated: true, completionHandler: null);
                }
                catch (Exception)
                {
                    _isDialogOpen = false;
                }
            });
        }

        private static UIViewController? GetTopViewController()
        {
            UIWindow? keyWindow = null;
            if (UIDevice.CurrentDevice.CheckSystemVersion(13, 0))
            {
                foreach (var scene in UIApplication.SharedApplication.ConnectedScenes)
                {
                    if (scene is UIWindowScene ws)
                    {
                        foreach (var w in ws.Windows)
                        {
                            if (w.IsKeyWindow) { keyWindow = w; break; }
                        }
                        if (keyWindow != null) break;
                    }
                }
            }
#pragma warning disable CA1422, CS0618
            keyWindow ??= UIApplication.SharedApplication.KeyWindow;
#pragma warning restore CA1422, CS0618
            var vc = keyWindow?.RootViewController;
            while (vc?.PresentedViewController != null)
                vc = vc.PresentedViewController;
            return vc;
        }
    }
}
'''
with open("MuIos/IosTextFieldControl.cs", "w", encoding="utf-8") as f:
    f.write(ios_textfield_cs)
print("[iOS] Created MuIos/IosTextFieldControl.cs")

# 8. Update MuIos/Program.cs: Writable Documents/Data, IosTextFieldControl, IdleTimerDisabled, Mobile defaults
ios_program_cs = r'''using System;
using System.IO;
using Client.Main;
using Client.Main.Controls.UI;
using Foundation;
using UIKit;

namespace MuIos
{
    [Register("AppDelegate")]
    class Program : UIApplicationDelegate
    {
        private static MuGame? _game;

        internal static void RunGame()
        {
            try
            {
                UIApplication.SharedApplication.IdleTimerDisabled = true;
            }
            catch { }

            // iOS app bundle is read-only: store downloaded MU Data inside Documents/Data
            string docs = Environment.GetFolderPath(Environment.SpecialFolder.MyDocuments);
            Constants.DataPath = Path.Combine(docs, "Data");
            Directory.CreateDirectory(Constants.DataPath);

            // Apply mobile GPU defaults for smooth iPhone/iPad performance
            Constants.DRAW_GRASS = false;
            Constants.ENABLE_DYNAMIC_LIGHTS = false;
            Constants.ENABLE_DYNAMIC_LIGHTING_SHADER = true;
            Constants.ENABLE_TERRAIN_GPU_LIGHTING = false;
            Constants.OPTIMIZE_FOR_INTEGRATED_GPU = true;

            TextFieldControl.ControlType = typeof(IosTextFieldControl);

            _game = new MuGame();
            _game.Run();
        }

        static void Main(string[] args)
        {
            UIApplication.Main(args, null, typeof(Program));
        }

        public override void FinishedLaunching(UIApplication app)
        {
            RunGame();
        }
    }
}
'''
with open("MuIos/Program.cs", "w", encoding="utf-8") as f:
    f.write(ios_program_cs)
print("[iOS] Upgraded MuIos/Program.cs")

# 9. Update MuIos/Info.plist (MU Phượng Hoàng branding, Bundle ID, Version 4.3, ATS, Fullscreen Landscape)
info_plist = '''<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
\t<key>CFBundleDisplayName</key>
\t<string>MU Phượng Hoàng</string>
\t<key>CFBundleName</key>
\t<string>MU Phượng Hoàng</string>
\t<key>CFBundleIdentifier</key>
\t<string>site.muphuonghoang.ios</string>
\t<key>CFBundleShortVersionString</key>
\t<string>4.3</string>
\t<key>CFBundleVersion</key>
\t<string>31</string>
\t<key>CFBundleIconFiles</key>
\t<array>
\t\t<string>AppIcon.png</string>
\t\t<string>GameThumbnail.png</string>
\t</array>
\t<key>MinimumOSVersion</key>
\t<string>14.0</string>
\t<key>UISupportedInterfaceOrientations</key>
\t<array>
\t\t<string>UIInterfaceOrientationLandscapeLeft</string>
\t\t<string>UIInterfaceOrientationLandscapeRight</string>
\t</array>
\t<key>UISupportedInterfaceOrientations~ipad</key>
\t<array>
\t\t<string>UIInterfaceOrientationLandscapeLeft</string>
\t\t<string>UIInterfaceOrientationLandscapeRight</string>
\t</array>
\t<key>UIRequiresFullScreen</key>
\t<true/>
\t<key>UIStatusBarHidden</key>
\t<true/>
\t<key>UILaunchScreen</key>
\t<dict/>
\t<key>NSAppTransportSecurity</key>
\t<dict>
\t\t<key>NSAllowsArbitraryLoads</key>
\t\t<true/>
\t</dict>
\t<key>UIDeviceFamily</key>
\t<array>
\t\t<integer>1</integer>
\t\t<integer>2</integer>
\t</array>
</dict>
</plist>
'''
with open("MuIos/Info.plist", "w", encoding="utf-8") as f:
    f.write(info_plist)
if os.path.exists("MuIos/LaunchScreen.storyboard"):
    os.remove("MuIos/LaunchScreen.storyboard")
print("[iOS] Updated MuIos/Info.plist (using iOS 14+ UILaunchScreen, removed legacy LaunchScreen.storyboard)")

# 10. Update MuIos/MuIos.csproj for ios-arm64 release + precompiled Content/*.xnb (from Windows MGCB job)
ios_csproj = '''<Project Sdk="Microsoft.NET.Sdk">

  <PropertyGroup>
    <TargetFramework>net10.0-ios</TargetFramework>
    <RuntimeIdentifier>ios-arm64</RuntimeIdentifier>
    <OutputType>Exe</OutputType>
    <Nullable>enable</Nullable>
    <SupportedOSPlatformVersion>14.0</SupportedOSPlatformVersion>
    <EnableCodeSigning>false</EnableCodeSigning>
    <CodesignRequireProvisioningProfile>false</CodesignRequireProvisioningProfile>
    <_RequireCodeSigning>false</_RequireCodeSigning>
    <RequireCodeSigning>false</RequireCodeSigning>
    <CodesignKey></CodesignKey>
    <SkipXcodeVersionCheck>true</SkipXcodeVersionCheck>
    <UseInterpreter>true</UseInterpreter>
    <PublishTrimmed>true</PublishTrimmed>
    <MtouchLink>None</MtouchLink>
    <MtouchNoSymbolStrip>true</MtouchNoSymbolStrip>
    <EnableDefaultBundleResourceItems>false</EnableDefaultBundleResourceItems>
    <ClientMainTargetFramework>net10.0-ios</ClientMainTargetFramework>
    <UseSourceGenerators>true</UseSourceGenerators>
    <DefineConstants>$(DefineConstants);IOS;PERFORMANCE_RELEASE</DefineConstants>
  </PropertyGroup>

  <ItemGroup>
    <PackageReference Include="MonoGame.Framework.iOS" Version="3.8.6.1" />
  </ItemGroup>

  <ItemGroup>
    <BundleResource Include="AppIcon.png" />
    <BundleResource Include="GameThumbnail.png" />
    <BundleResource Include="Default.png" Condition="Exists('Default.png')" />
    <BundleResource Include="Content\\**\\*.xnb" Link="Content\\%(RecursiveDir)%(Filename)%(Extension)" Condition="Exists('Content')" />
  </ItemGroup>

  <ItemGroup>
    <ProjectReference Include="..\\Client.Main\\Client.Main.csproj" />
  </ItemGroup>

</Project>
'''
with open("MuIos/MuIos.csproj", "w", encoding="utf-8") as f:
    f.write(ios_csproj)
print("[iOS] Updated MuIos/MuIos.csproj for ios-arm64!")
