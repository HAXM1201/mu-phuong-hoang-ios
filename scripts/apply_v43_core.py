# ------------------------------------------------------------------
# 1. Content.Android.mgcb: add PhoenixLogo.png
# ------------------------------------------------------------------
with open("Client.Main/MGContent/Content.Android.mgcb", "r", encoding="utf-8") as f:
    mgcb = f.read()
if "PhoenixLogo.png" not in mgcb:
    block = """
#begin PhoenixLogo.png
/importer:TextureImporter
/processor:TextureProcessor
/build:PhoenixLogo.png
"""
    mgcb = mgcb.rstrip() + "\n" + block
    with open("Client.Main/MGContent/Content.Android.mgcb", "w", encoding="utf-8") as f:
        f.write(mgcb)

# ------------------------------------------------------------------
# 2. Constants.cs: sync trace delegate
# ------------------------------------------------------------------
with open("Client.Main/Constants.cs", "r", encoding="utf-8") as f:
    src = f.read()
marker = "public static float FOV_SCALE = 1f;"
assert marker in src
src = src.replace(marker, marker + "\n        public static Action<string> AndroidTraceLog;\n        public static bool MobilePkMode = false;\n        public static bool MOBILE_STRETCH_SCREEN = false;")
with open("Client.Main/Constants.cs", "w", encoding="utf-8") as f:
    f.write(src)

# ------------------------------------------------------------------
# 3. WorldObjectFactory.cs: replace Expression.Compile() with Activator
# ------------------------------------------------------------------
with open("Client.Main/Objects/WorldObjectFactory.cs", "r", encoding="utf-8") as f:
    src = f.read()
old_factory = """            var ctor = _ctorCache.GetOrAdd(objectType, static t =>
            {
                var newExpr = Expression.New(t);
                var castExpr = Expression.Convert(newExpr, typeof(WorldObject));
                return Expression.Lambda<Func<WorldObject>>(castExpr).Compile();
            });
            return ctor();"""
new_factory = "            return (WorldObject)Activator.CreateInstance(objectType)!;"
assert old_factory in src
src = src.replace(old_factory, new_factory, 1)
with open("Client.Main/Objects/WorldObjectFactory.cs", "w", encoding="utf-8") as f:
    f.write(src)

# ------------------------------------------------------------------
# 4. LoadScene.cs: SKIP ServerConfigScene -> go straight to LoginScene!
# ------------------------------------------------------------------
with open("Client.Main/Scenes/LoadScene.cs", "r", encoding="utf-8") as f:
    src = f.read()
old_next = """            if (OperatingSystem.IsAndroid())
                nextSceneType = typeof(ServerConfigScene);"""
new_next = """            if (!MuGame.IsMainThread)
                await MuGame.YieldToNextFrameAsync("LoadScene.Transition", Client.Main.Controllers.MainThreadDispatcher.WorkPriority.Critical);

            if (OperatingSystem.IsAndroid())
                nextSceneType = typeof(LoginScene);"""
assert old_next in src
src = src.replace(old_next, new_next, 1)
src = src.replace('Title = "Game Data"', 'Title = "MU Phượng Hoàng"', 1)
src = src.replace(
    'MuGame.Instance.ChangeScene(nextScene);',
    'if (!MuGame.IsMainThread) await MuGame.YieldToNextFrameAsync("LoadScene.ChangeScene", Client.Main.Controllers.MainThreadDispatcher.WorkPriority.Critical);\n            MuGame.Instance.ChangeScene(nextScene);',
    1
)
with open("Client.Main/Scenes/LoadScene.cs", "w", encoding="utf-8") as f:
    f.write(src)

# ------------------------------------------------------------------
# 4b. GameControl.cs: ALWAYS marshal Load() and AfterLoad() back to Main GL Thread!
#     (Prevents black screen on Android startup AND random Noria native GL crashes!)
# ------------------------------------------------------------------
with open("Client.Main/Controls/GameControl.cs", "r", encoding="utf-8") as f:
    src = f.read()

old_gc_init = """                await Task.WhenAll(taskList);

                await Load();
                AfterLoad();

                Status = GameControlStatus.Ready;"""

new_gc_init = """                await Task.WhenAll(taskList);

                if (!MuGame.IsMainThread)
                    await MuGame.YieldToNextFrameAsync("GameControl.PreLoad", Client.Main.Controllers.MainThreadDispatcher.WorkPriority.Critical);

                await Load();

                if (!MuGame.IsMainThread)
                    await MuGame.YieldToNextFrameAsync("GameControl.AfterLoad", Client.Main.Controllers.MainThreadDispatcher.WorkPriority.Critical);

                AfterLoad();

                Status = GameControlStatus.Ready;"""
assert old_gc_init in src, "GameControl.Initialize block not found"
src = src.replace(old_gc_init, new_gc_init, 1)

with open("Client.Main/Controls/GameControl.cs", "w", encoding="utf-8") as f:
    f.write(src)

# ------------------------------------------------------------------
# 5. LoginDialog.cs: Brand dialog + Remember Account ([X] Nho tai khoan)
# ------------------------------------------------------------------
with open("Client.Main/Controls/UI/Login/LoginDialog.cs", "r", encoding="utf-8") as f:
    src = f.read()

src = src.replace('using System;', 'using System;\nusing System.IO;\nusing System.Text;', 1)
src = src.replace('Text = "MU Online"', 'Text = "MU PHƯỢNG HOÀNG"', 1)
src = src.replace('Text = "User"', 'Text = "Tài khoản"', 1)
src = src.replace('Text = "Password"', 'Text = "Mật khẩu"', 1)
src = src.replace('CreateClassicButton("OK"', 'CreateClassicButton("ĐĂNG NHẬP"', 1)
src = src.replace('CreateClassicButton("CANCEL"', 'CreateClassicButton("HỦY"', 1)
src = src.replace('Text = "OpenMU Server 1"', 'Text = "Máy Chủ 1 - Phượng Hoàng"', 1)

src = src.replace(
    '        private readonly ButtonControl _classicCancelButton;',
    '        private readonly ButtonControl _classicCancelButton;\n        private readonly ButtonControl _rememberButton;\n        private bool _rememberAccount = true;',
    1
)

old_ctor_end = """            _classicCancelButton = CreateClassicButton("HỦY", ModernHudTheme.BgLight);
            _classicCancelButton.Click += CancelButton_Click;
            Controls.Add(_classicCancelButton);

            ApplyThemeLayout();"""

new_ctor_end = """            _classicCancelButton = CreateClassicButton("HỦY", ModernHudTheme.BgLight);
            _classicCancelButton.Click += CancelButton_Click;
            Controls.Add(_classicCancelButton);

            _rememberButton = CreateClassicButton("[X] Nhớ tài khoản", new Color(24, 38, 28));
            _rememberButton.Click += RememberButton_Click;
            Controls.Add(_rememberButton);

            LoadSavedCredentials();
            UpdateRememberButtonVisual();
            ApplyThemeLayout();"""
assert old_ctor_end in src, "LoginDialog ctor end not found"
src = src.replace(old_ctor_end, new_ctor_end, 1)

old_panel_size = """            ControlSize = classic
                ? new Point(LoginLayout.PanelWidth, LoginLayout.PanelHeight)
                : new Point(300, 200);"""
new_panel_size = """            ControlSize = classic
                ? new Point(LoginLayout.PanelWidth, LoginLayout.PanelHeight + 36)
                : new Point(300, 236);"""
assert old_panel_size in src, "LoginDialog PanelSize not found"
src = src.replace(old_panel_size, new_panel_size, 1)

old_classic_btns = """                _classicOkButton.X = LoginLayout.OkX;
                _classicOkButton.Y = LoginLayout.OkY;
                _classicOkButton.ViewSize = new Point(LoginLayout.OkWidth, LoginLayout.OkHeight);
                _classicCancelButton.X = LoginLayout.CancelX;
                _classicCancelButton.Y = LoginLayout.CancelY;
                _classicCancelButton.ViewSize = new Point(LoginLayout.CancelWidth, LoginLayout.CancelHeight);"""
new_classic_btns = """                _rememberButton.X = LoginLayout.PasswordInputX;
                _rememberButton.Y = LoginLayout.PasswordInputY + LoginLayout.InputHeight + 8;
                _rememberButton.ViewSize = new Point(LoginLayout.InputWidth, 26);
                _classicOkButton.X = LoginLayout.OkX;
                _classicOkButton.Y = LoginLayout.OkY + 36;
                _classicOkButton.ViewSize = new Point(LoginLayout.OkWidth, LoginLayout.OkHeight);
                _classicCancelButton.X = LoginLayout.CancelX;
                _classicCancelButton.Y = LoginLayout.CancelY + 36;
                _classicCancelButton.ViewSize = new Point(LoginLayout.CancelWidth, LoginLayout.CancelHeight);"""
assert old_classic_btns in src, "LoginDialog classic buttons not found"
src = src.replace(old_classic_btns, new_classic_btns, 1)

old_modern_btns = """                _userInput.Skin = TextFieldSkin.NineSlice;
                _passwordInput.Skin = TextFieldSkin.NineSlice;
            }"""
new_modern_btns = """                _userInput.Skin = TextFieldSkin.NineSlice;
                _passwordInput.Skin = TextFieldSkin.NineSlice;
                _rememberButton.X = 100;
                _rememberButton.Y = 148;
                _rememberButton.ViewSize = new Point(176, 24);
                _line2.Y = 182;
                _okButton.Y = 192;
            }"""
assert old_modern_btns in src, "LoginDialog modern layout not found"
src = src.replace(old_modern_btns, new_modern_btns, 1)

old_draw_sep = """            Rectangle separator = new(rect.X + 10, rect.Y + LoginLayout.LineBottomY, rect.Width - 20, 1);
            sprite.Draw(GraphicsManager.Instance.Pixel, separator, ModernHudTheme.BorderInner * 0.8f);

            _titleLabel.Draw(gameTime);
            _serverNameLabel.Draw(gameTime);
            _userLabel.Draw(gameTime);
            _passwordLabel.Draw(gameTime);
            _userInput.Draw(gameTime);
            _passwordInput.Draw(gameTime);
            _classicOkButton.Draw(gameTime);
            _classicCancelButton.Draw(gameTime);"""

new_draw_sep = """            Rectangle separator = new(rect.X + 10, rect.Y + LoginLayout.LineBottomY + 36, rect.Width - 20, 1);
            sprite.Draw(GraphicsManager.Instance.Pixel, separator, ModernHudTheme.BorderInner * 0.8f);

            _titleLabel.Draw(gameTime);
            _serverNameLabel.Draw(gameTime);
            _userLabel.Draw(gameTime);
            _passwordLabel.Draw(gameTime);
            _userInput.Draw(gameTime);
            _passwordInput.Draw(gameTime);
            _rememberButton.Draw(gameTime);
            _classicOkButton.Draw(gameTime);
            _classicCancelButton.Draw(gameTime);"""
assert old_draw_sep in src, "LoginDialog Draw block not found"
src = src.replace(old_draw_sep, new_draw_sep, 1)

old_attempt = """            LoginAttempt?.Invoke(this, EventArgs.Empty);
        }"""
new_attempt = """            SaveCredentialsIfNeeded();
            LoginAttempt?.Invoke(this, EventArgs.Empty);
        }

        private static string SavedLoginFilePath =>
            Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Personal), "mu_saved_login.txt");

        private void RememberButton_Click(object sender, EventArgs e)
        {
            _rememberAccount = !_rememberAccount;
            UpdateRememberButtonVisual();
            if (!_rememberAccount)
            {
                try { if (File.Exists(SavedLoginFilePath)) File.Delete(SavedLoginFilePath); } catch { }
            }
        }

        private void UpdateRememberButtonVisual()
        {
            if (_rememberButton == null) return;
            _rememberButton.Text = _rememberAccount ? "[X] Nhớ tài khoản" : "[ ] Nhớ tài khoản";
            _rememberButton.BackgroundColor = _rememberAccount ? new Color(26, 56, 36) : new Color(24, 26, 34);
            _rememberButton.HoverBackgroundColor = _rememberAccount ? new Color(36, 74, 48) : new Color(36, 40, 50);
            _rememberButton.TextColor = _rememberAccount ? new Color(145, 255, 175) : new Color(175, 180, 195);
            _rememberButton.HoverTextColor = _rememberButton.TextColor;
            _rememberButton.BorderColor = _rememberAccount ? new Color(85, 195, 115) : ModernHudTheme.BorderInner;
        }

        private void LoadSavedCredentials()
        {
            try
            {
                string path = SavedLoginFilePath;
                if (!File.Exists(path)) return;
                string raw = Encoding.UTF8.GetString(Convert.FromBase64String(File.ReadAllText(path).Trim()));
                string[] parts = raw.Split('\\n');
                if (parts.Length >= 3 && parts[0] == "1")
                {
                    _rememberAccount = true;
                    _userInput.Value = parts[1];
                    _passwordInput.Value = parts[2];
                }
            }
            catch { }
        }

        private void SaveCredentialsIfNeeded()
        {
            try
            {
                string path = SavedLoginFilePath;
                if (!_rememberAccount)
                {
                    if (File.Exists(path)) File.Delete(path);
                    return;
                }
                string user = _userInput.Value ?? string.Empty;
                string pass = _passwordInput.Value ?? string.Empty;
                if (string.IsNullOrWhiteSpace(user)) return;
                string dir = Path.GetDirectoryName(path);
                if (!string.IsNullOrEmpty(dir)) Directory.CreateDirectory(dir);
                string encoded = Convert.ToBase64String(Encoding.UTF8.GetBytes($"1\\n{user}\\n{pass}"));
                File.WriteAllText(path, encoded);
            }
            catch { }
        }"""
assert old_attempt in src, "LoginDialog AttemptLogin not found"
src = src.replace(old_attempt, new_attempt, 1)

with open("Client.Main/Controls/UI/Login/LoginDialog.cs", "w", encoding="utf-8") as f:
    f.write(src)

# ------------------------------------------------------------------
# 6. LoginScene.cs: Phoenix header logo + auto-connect Server 1 to ID/Pass
# ------------------------------------------------------------------
with open("Client.Main/Scenes/LoginScene.cs", "r", encoding="utf-8") as f:
    src = f.read()

if "using Microsoft.Xna.Framework.Graphics;" not in src:
    src = src.replace(
        "using Microsoft.Xna.Framework;",
        "using Microsoft.Xna.Framework;\nusing Microsoft.Xna.Framework.Graphics;\nusing Client.Main.Helpers;",
        1
    )

src = src.replace(
    "        private bool _uiInitialized = false; // Flag for one-time UI initialization",
    "        private bool _uiInitialized = false; // Flag for one-time UI initialization\n        private bool _autoSelectedServer = false;\n        private Texture2D _phoenixLogoTexture;",
    1
)

src = src.replace(
    "                Visible = true // Status label usually always visible",
    "                Visible = false // Hidden for clean MU Phuong Hoang UI",
    1
)

old_load_theme = '            SoundController.Instance.PlayBackgroundMusic("Music/login_theme.mp3");'
new_load_theme = '''            try
            {
                _phoenixLogoTexture = MuGame.Instance.Content.Load<Texture2D>("PhoenixLogo");
            }
            catch (Exception ex)
            {
                _logger?.LogWarning(ex, "Could not load PhoenixLogo texture.");
            }
            SoundController.Instance.PlayBackgroundMusic("Music/login_theme.mp3");'''
assert old_load_theme in src
src = src.replace(old_load_theme, new_load_theme, 1)

old_srv_recv = """                PopulateServerList(servers);
                HandleConnectionStateChange(this, _networkManager.CurrentState);"""
new_srv_recv = """                PopulateServerList(servers);
                if (!TryAutoConnectFirstServer(servers))
                {
                    HandleConnectionStateChange(this, _networkManager.CurrentState);
                }"""
assert old_srv_recv in src
src = src.replace(old_srv_recv, new_srv_recv, 1)

old_cache_recv = """                PopulateServerList(cachedServers.ToList());
                HandleConnectionStateChange(this, _networkManager.CurrentState);"""
new_cache_recv = """                var cachedList = cachedServers.ToList();
                PopulateServerList(cachedList);
                if (!TryAutoConnectFirstServer(cachedList))
                {
                    HandleConnectionStateChange(this, _networkManager.CurrentState);
                }"""
assert old_cache_recv in src
src = src.replace(old_cache_recv, new_cache_recv, 1)

old_helper = "        // --- Helper Methods ---"
new_helper = """        private bool TryAutoConnectFirstServer(List<ServerInfo> servers)
        {
            if (_autoSelectedServer || servers == null || servers.Count == 0)
                return false;

            var target = servers.FirstOrDefault(s => s.ServerId == 0) ?? servers[0];
            _autoSelectedServer = true;
            _logger.LogInformation("Auto-connecting to server ID={ServerId}...", target.ServerId);

            if (_loginDialog != null)
            {
                _loginDialog.ServerName = $"Máy Chủ {target.ServerId + 1} - Phượng Hoàng";
                _loginDialog.Visible = true;
                _loginDialog.BringToFront();
            }

            if (_serverList != null) _serverList.Visible = false;
            if (_nonEventGroup != null) _nonEventGroup.Visible = false;
            if (_eventGroup != null) _eventGroup.Visible = false;

            _ = _networkManager.RequestGameServerConnectionAsync((byte)target.ServerId);
            return true;
        }

        public override void Draw(GameTime gameTime)
        {
            base.Draw(gameTime);

            if (_phoenixLogoTexture != null && Status == GameControlStatus.Ready)
            {
                int logoW = Math.Min(540, (int)(UiScaler.VirtualSize.X * 0.46f));
                int logoH = (int)(logoW * ((float)_phoenixLogoTexture.Height / _phoenixLogoTexture.Width));
                int logoX = (UiScaler.VirtualSize.X - logoW) / 2;
                int logoY = 14;

                using (new SpriteBatchScope(
                           GraphicsManager.Instance.Sprite,
                           SpriteSortMode.Deferred,
                           BlendState.AlphaBlend,
                           SamplerState.LinearClamp,
                           DepthStencilState.None,
                           null,
                           null,
                           UiScaler.SpriteTransform))
                {
                    GraphicsManager.Instance.Sprite.Draw(
                        _phoenixLogoTexture,
                        new Rectangle(logoX, logoY, logoW, logoH),
                        Color.White);
                }
            }
        }

        // --- Helper Methods ---"""
assert old_helper in src
src = src.replace(old_helper, new_helper, 1)

with open("Client.Main/Scenes/LoginScene.cs", "w", encoding="utf-8") as f:
    f.write(src)

# ------------------------------------------------------------------
# 7. TerrainLightManager.cs: Thread-safe lock (FIXES NORIA CRASH!)
# ------------------------------------------------------------------
with open("Client.Main/Controls/Terrain/TerrainLightManager.cs", "r", encoding="utf-8") as f:
    src = f.read()

old_fields = "        private readonly List<DynamicLight> _dynamicLights = new();"
new_fields = """        private readonly object _lightLock = new();
        private readonly List<DynamicLight> _dynamicLights = new();"""
assert old_fields in src
src = src.replace(old_fields, new_fields, 1)

old_add_rem = """        public void AddDynamicLight(DynamicLight light)
        {
            if (light == null)
                return;

            if (!_dynamicLightSet.Add(light))
            {
                DuplicateAddsRejectedCount++;
                return;
            }

            _dynamicLights.Add(light);
            RegisterOwnerLight(light);
            MarkSnapshotsDirty();
        }

        public void RemoveDynamicLight(DynamicLight light)
        {
            if (light == null)
                return;

            if (!_dynamicLightSet.Remove(light))
                return;

            _dynamicLights.Remove(light);
            UnregisterOwnerLight(light);
            MarkSnapshotsDirty();
        }

        public void RemoveDynamicLightsByOwner(WorldObject owner)
        {
            if (owner == null)
                return;

            if (!_lightsByOwner.TryGetValue(owner, out var lights) || lights.Count == 0)
            {
                _lightsByOwner.Remove(owner);
                return;
            }

            foreach (var light in lights)
            {
                if (_dynamicLightSet.Remove(light))
                    _dynamicLights.Remove(light);
            }

            _lightsByOwner.Remove(owner);
            MarkSnapshotsDirty();
        }"""

new_add_rem = """        public void AddDynamicLight(DynamicLight light)
        {
            if (light == null)
                return;

            lock (_lightLock)
            {
                if (!_dynamicLightSet.Add(light))
                {
                    DuplicateAddsRejectedCount++;
                    return;
                }

                _dynamicLights.Add(light);
                RegisterOwnerLight(light);
                MarkSnapshotsDirty();
            }
        }

        public void RemoveDynamicLight(DynamicLight light)
        {
            if (light == null)
                return;

            lock (_lightLock)
            {
                if (!_dynamicLightSet.Remove(light))
                    return;

                _dynamicLights.Remove(light);
                UnregisterOwnerLight(light);
                MarkSnapshotsDirty();
            }
        }

        public void RemoveDynamicLightsByOwner(WorldObject owner)
        {
            if (owner == null)
                return;

            lock (_lightLock)
            {
                if (!_lightsByOwner.TryGetValue(owner, out var lights) || lights.Count == 0)
                {
                    _lightsByOwner.Remove(owner);
                    return;
                }

                foreach (var light in lights)
                {
                    if (_dynamicLightSet.Remove(light))
                        _dynamicLights.Remove(light);
                }

                _lightsByOwner.Remove(owner);
                MarkSnapshotsDirty();
            }
        }"""
assert old_add_rem in src
src = src.replace(old_add_rem, new_add_rem, 1)

old_loop = """            for (int i = 0; i < _dynamicLights.Count; i++)
            {
                var light = _dynamicLights[i];
                if (!IsLightDataValid(light) || light.Intensity <= 0.001f)
                    continue;

                if (useLowQualityDistance)
                {
                    var lightPos = new Vector2(light.Position.X, light.Position.Y);
                    if (Vector2.DistanceSquared(cam2, lightPos) > lowQualityDistSq)
                        continue;
                }

                _activeLights.Add(new DynamicLightSnapshot(light.Position, light.Color, light.Radius, light.Intensity));
            }"""
new_loop = """            lock (_lightLock)
            {
                for (int i = 0; i < _dynamicLights.Count; i++)
                {
                    var light = _dynamicLights[i];
                    if (!IsLightDataValid(light) || light.Intensity <= 0.001f)
                        continue;

                    if (useLowQualityDistance)
                    {
                        var lightPos = new Vector2(light.Position.X, light.Position.Y);
                        if (Vector2.DistanceSquared(cam2, lightPos) > lowQualityDistSq)
                            continue;
                    }

                    _activeLights.Add(new DynamicLightSnapshot(light.Position, light.Color, light.Radius, light.Intensity));
                }
            }"""
assert old_loop in src
src = src.replace(old_loop, new_loop, 1)

old_sweep = """        private bool SweepInvalidLights(WorldControl world)
        {
            if (_dynamicLights.Count == 0)
                return false;

            bool changed = false;
            for (int i = _dynamicLights.Count - 1; i >= 0; i--)
            {
                var light = _dynamicLights[i];
                if (!IsLightValid(light, world))
                {
                    if (light != null)
                    {
                        _dynamicLightSet.Remove(light);
                        UnregisterOwnerLight(light);
                    }

                    _dynamicLights.RemoveAt(i);
                    OrphanLightsPrunedCount++;
                    changed = true;
                }
            }

            return changed;
        }"""
new_sweep = """        private bool SweepInvalidLights(WorldControl world)
        {
            lock (_lightLock)
            {
                if (_dynamicLights.Count == 0)
                    return false;

                bool changed = false;
                for (int i = _dynamicLights.Count - 1; i >= 0; i--)
                {
                    var light = _dynamicLights[i];
                    if (!IsLightValid(light, world))
                    {
                        if (light != null)
                        {
                            _dynamicLightSet.Remove(light);
                            UnregisterOwnerLight(light);
                        }

                        _dynamicLights.RemoveAt(i);
                        OrphanLightsPrunedCount++;
                        changed = true;
                    }
                }

                return changed;
            }
        }"""
assert old_sweep in src
src = src.replace(old_sweep, new_sweep, 1)

with open("Client.Main/Controls/Terrain/TerrainLightManager.cs", "w", encoding="utf-8") as f:
    f.write(src)

# ------------------------------------------------------------------
# 7b. WorldControl.cs: Marshal Object_PositionChanged / Object_StatusChanged to MainThread + Safe Batched Map Object Loading (FIXES NORIA CRASH!)
# ------------------------------------------------------------------
with open("Client.Main/Controls/WorldControl.cs", "r", encoding="utf-8") as f:
    src = f.read()

old_pos_changed = """        private void Object_PositionChanged(object sender, EventArgs e)
        {
            if (sender is WorldObject obj)
            {
                // Position can change several times while a modular actor updates its root,
                // equipment and helper transforms. Defer spatial-bucket maintenance so each
                // root is re-registered at most once before the next culling/query phase.
                _positionDirtyObjects.Add(obj);
                _spatialDirtyObjects.Add(obj);
            }
            else
            {
                _dirtyVisibleObjects = true;
            }

            MarkWorldGeometryChanged();
        }"""

new_pos_changed = """        private void Object_PositionChanged(object sender, EventArgs e)
        {
            if (!MuGame.IsMainThread)
            {
                MuGame.ScheduleOnMainThread(() => Object_PositionChanged(sender, e));
                return;
            }
            if (sender is WorldObject obj)
            {
                _positionDirtyObjects.Add(obj);
                _spatialDirtyObjects.Add(obj);
            }
            else
            {
                _dirtyVisibleObjects = true;
            }

            MarkWorldGeometryChanged();
        }"""
assert old_pos_changed in src, "WorldControl.Object_PositionChanged not found"
src = src.replace(old_pos_changed, new_pos_changed, 1)

old_status_changed = """        private void Object_StatusChanged(object sender, EventArgs e)
        {
            if (sender is not WorldObject obj)
                return;

            if (obj.Status == GameControlStatus.Ready)"""

new_status_changed = """        private void Object_StatusChanged(object sender, EventArgs e)
        {
            if (sender is not WorldObject obj)
                return;

            if (!MuGame.IsMainThread)
            {
                MuGame.ScheduleOnMainThread(() => Object_StatusChanged(sender, e));
                return;
            }

            if (obj.Status == GameControlStatus.Ready)"""
assert old_status_changed in src, "WorldControl.Object_StatusChanged not found"
src = src.replace(old_status_changed, new_status_changed, 1)

old_obj_load = """                foreach (var mapObj in obj.Objects)
                {
                    var instance = WorldObjectFactory.CreateMapTileObject(this, mapObj);
                    if (instance != null) tasks.Add(instance.Load());
                }
            }

            // tasks.Add(Container.Load());
            await Task.WhenAll(tasks);"""

new_obj_load = """                var mapInstances = new List<WorldObject>();
                foreach (var mapObj in obj.Objects)
                {
                    try
                    {
                        var instance = WorldObjectFactory.CreateMapTileObject(this, mapObj);
                        if (instance != null) mapInstances.Add(instance);
                    }
                    catch { }
                }

                // Load in safe batches of 16 with per-object isolation (prevents Android thread/GLES storms on Noria)
                const int batchSize = 16;
                for (int b = 0; b < mapInstances.Count; b += batchSize)
                {
                    int end = Math.Min(b + batchSize, mapInstances.Count);
                    var batch = new List<Task>(end - b);
                    for (int idx = b; idx < end; idx++)
                    {
                        var inst = mapInstances[idx];
                        batch.Add(SafeLoadWorldObjectAsync(inst));
                    }
                    await Task.WhenAll(batch);
                }
            }

            await Task.WhenAll(tasks);

            if (!MuGame.IsMainThread)
                await MuGame.YieldToNextFrameAsync("WorldControl.PostLoad", Client.Main.Controllers.MainThreadDispatcher.WorkPriority.Critical);"""
assert old_obj_load in src, "WorldControl OBJ load loop not found"
src = src.replace(old_obj_load, new_obj_load, 1)

# Also ensure WorldControl.Load() is on Main GL Thread before touching GraphicsDevice.Viewport
old_wc_base = """        public override async Task Load()
        {
            await base.Load();

            CreateMapTileObjects();"""
new_wc_base = """        public override async Task Load()
        {
            await base.Load();

            if (!MuGame.IsMainThread)
                await MuGame.YieldToNextFrameAsync("WorldControl.PreLoad", Client.Main.Controllers.MainThreadDispatcher.WorkPriority.Critical);

            CreateMapTileObjects();"""
assert old_wc_base in src, "WorldControl.Load header not found"
src = src.replace(old_wc_base, new_wc_base, 1)

old_apply_audio = "        public void ApplyWorldAudio()"
new_apply_audio = """        private static async Task SafeLoadWorldObjectAsync(WorldObject instance)
        {
            try
            {
                await instance.Load();
            }
            catch (Exception ex)
            {
                Constants.AndroidTraceLog?.Invoke($"SafeLoadWorldObjectAsync failed for {instance.GetType().Name} (Type={instance.Type}): {ex.Message}");
            }
        }

        public void ApplyWorldAudio()"""
assert old_apply_audio in src, "ApplyWorldAudio marker not found"
src = src.replace(old_apply_audio, new_apply_audio, 1)

with open("Client.Main/Controls/WorldControl.cs", "w", encoding="utf-8") as f:
    f.write(src)

# ------------------------------------------------------------------
# 7c. NoriaObject.cs & RestPlaceObject.cs: Safe Android Noria rendering/loading
# ------------------------------------------------------------------
with open("Client.Main/Objects/Worlds/Noria/RestPlaceObject.cs", "r", encoding="utf-8") as f:
    src = f.read()
src = src.replace("            DrawBoundingBox3D();", "            // DrawBoundingBox3D removed from Update (must not touch GraphicsDevice in Update)", 1)
with open("Client.Main/Objects/Worlds/Noria/RestPlaceObject.cs", "w", encoding="utf-8") as f:
    f.write(src)

with open("Client.Main/Objects/Worlds/Noria/NoriaObject.cs", "r", encoding="utf-8") as f:
    src = f.read()
old_glow = """            if (glowRadiusTiles > 0f)
            {
                _glowLight = new MapObjectGlowLight(this, Constants.TERRAIN_SCALE * glowRadiusTiles, 0.7f);
                _glowLight.Register();
            }"""
new_glow = """            if (glowRadiusTiles > 0f && Constants.ENABLE_DYNAMIC_LIGHTS)
            {
                _glowLight = new MapObjectGlowLight(this, Constants.TERRAIN_SCALE * glowRadiusTiles, 0.7f);
                MuGame.ScheduleOnMainThread(() => { try { _glowLight?.Register(); } catch { } });
            }"""
assert old_glow in src, "NoriaObject glow block not found"
src = src.replace(old_glow, new_glow, 1)

old_noria_draw = """        public override void DrawAfter(GameTime gameTime)
        {
            if (_spriteBatch == null || Camera.Instance == null ||
                !_owner.Visible || _owner.Status != GameControlStatus.Ready)
            {
                return;
            }"""
new_noria_draw = """        public override void DrawAfter(GameTime gameTime)
        {
            if (_spriteBatch == null || Camera.Instance == null ||
                !_owner.Visible || _owner.Status != GameControlStatus.Ready ||
                _lightTexture == null || _lightTexture.IsDisposed)
            {
                return;
            }"""
assert old_noria_draw in src, "NoriaObject DrawAfter guard not found"
src = src.replace(old_noria_draw, new_noria_draw, 1)

with open("Client.Main/Objects/Worlds/Noria/NoriaObject.cs", "w", encoding="utf-8") as f:
    f.write(src)

# Fix NoriaLeafAmbientEffect vertex/index allocation order race
with open("Client.Main/Objects/Worlds/Noria/NoriaLeafAmbientEffect.cs", "r", encoding="utf-8") as f:
    src = f.read()
old_leaf_load = """            await TextureLoader.Instance.Prepare(_texturePath);
            _texture = await TextureLoader.Instance.PrepareAndGetTexture(_texturePath) ?? GraphicsManager.Instance.Pixel;

            _vertices = new VertexPositionColorTexture[_maxParticles * 4];
            _indices = QuadIndexCache.Get(_maxParticles);"""
new_leaf_load = """            _vertices = new VertexPositionColorTexture[_maxParticles * 4];
            _indices = QuadIndexCache.Get(_maxParticles);

            await TextureLoader.Instance.Prepare(_texturePath);
            _texture = await TextureLoader.Instance.PrepareAndGetTexture(_texturePath) ?? GraphicsManager.Instance.Pixel;"""
assert old_leaf_load in src, "NoriaLeafAmbientEffect LoadContent block not found"
src = src.replace(old_leaf_load, new_leaf_load, 1)
src = src.replace(
    "if (_texture == null || _particles.Count == 0)",
    "if (_texture == null || _texture.IsDisposed || _vertices == null || _indices == null || _particles.Count == 0)",
    1
)
with open("Client.Main/Objects/Worlds/Noria/NoriaLeafAmbientEffect.cs", "w", encoding="utf-8") as f:
    f.write(src)

# ------------------------------------------------------------------
# 8. VirtualJoystickControl.cs: Silky-Smooth Multi-Touch + Wall-Slide + Immediate Stop
# ------------------------------------------------------------------
with open("Client.Main/Controls/UI/Game/Hud/Classic/VirtualJoystickControl.cs", "r", encoding="utf-8") as f:
    src = f.read()

src = src.replace(
    "using Microsoft.Xna.Framework.Input;",
    "using Microsoft.Xna.Framework.Input;\nusing Microsoft.Xna.Framework.Input.Touch;",
    1
)

src = src.replace(
    "private const float DeadZone = 0.28f;",
    "private const float DeadZone = 0.16f;",
    1
)

src = src.replace(
    "        private bool _active;",
    "        public static bool IsDragging { get; private set; }\n        private bool _active;\n        private int _touchId = -1;\n        private double _lastMoveEmitSec;",
    1
)

old_joy_upd = """            var hero = (Scene as GameScene)?.Hero;
            var mouse = MuGame.Instance.UiMouseState;
            var prev = MuGame.Instance.PrevUiMouseState;
            bool down = mouse.LeftButton == ButtonState.Pressed;
            bool prevDown = prev.LeftButton == ButtonState.Pressed;
            var p = new Vector2(mouse.Position.X, mouse.Position.Y);

            _center = Center;

            // Começa a arrastar se o toque iniciou dentro da base.
            if (!_active && down && !prevDown)
            {
                float startR = BaseRadius * 1.35f; // área de captura um pouco maior
                if (Vector2.Distance(p, _center) <= startR)
                {
                    _active = true;
                }
            }

            if (_active)
            {
                // Enquanto ativo, consome o ponteiro para o clique-no-mundo não disparar.
                Scene.SetMouseInputConsumed();

                if (!down)
                {
                    // Soltou: recentra o manípulo. NÃO chama StopMovement (deixa o char
                    // terminar o passo atual suavemente — evita o "pulo" ao soltar).
                    _active = false;
                    _knob = Vector2.Zero;
                    _lastDx = _lastDy = 0;   // zera a direção pra o próximo drag reemitir
                    return;
                }

                // Vetor do analógico (tela, y para baixo), clampeado ao raio da base.
                Vector2 v = p - _center;
                float dist = v.Length();
                float clamped = MathHelper.Clamp(dist, 0f, BaseRadius);
                Vector2 dir = dist > 0.0001f ? v / dist : Vector2.Zero;
                _knob = dir * clamped;

                float norm = clamped / BaseRadius; // 0..1
                if (norm < DeadZone || hero == null)
                {
                    // Zona morta: não move (mantém o manípulo desenhado).
                    return;
                }

                DriveMovement(hero, dir);
            }"""

new_joy_upd = """            var hero = (Scene as GameScene)?.Hero;
            var touches = MuGame.Instance.Touch;
            double nowSec = gameTime.TotalGameTime.TotalSeconds;
            _center = Center;

            bool down = false;
            Vector2 p = Vector2.Zero;

            if (touches.Count > 0 || _touchId >= 0)
            {
                bool found = false;
                if (_touchId >= 0)
                {
                    for (int i = 0; i < touches.Count; i++)
                    {
                        var t = touches[i];
                        if (t.Id == _touchId)
                        {
                            found = true;
                            if (t.State == TouchLocationState.Pressed || t.State == TouchLocationState.Moved)
                            {
                                down = true;
                                p = UiScaler.ToVirtual(t.Position);
                            }
                            break;
                        }
                    }
                    if (!found || !down)
                    {
                        _touchId = -1;
                        _active = false;
                        IsDragging = false;
                        _knob = Vector2.Zero;
                        _lastDx = _lastDy = 0;
                        hero?.StopMovement();
                        return;
                    }
                }
                else
                {
                    float startR = BaseRadius * 1.45f;
                    for (int i = 0; i < touches.Count; i++)
                    {
                        var t = touches[i];
                        if (t.State == TouchLocationState.Pressed)
                        {
                            var vp = UiScaler.ToVirtual(t.Position);
                            if (Vector2.Distance(vp, _center) <= startR)
                            {
                                _touchId = t.Id;
                                _active = true;
                                IsDragging = true;
                                down = true;
                                p = vp;
                                break;
                            }
                        }
                    }
                }
            }
            else
            {
                var mouse = MuGame.Instance.UiMouseState;
                var prev = MuGame.Instance.PrevUiMouseState;
                down = mouse.LeftButton == ButtonState.Pressed;
                bool prevDown = prev.LeftButton == ButtonState.Pressed;
                p = new Vector2(mouse.Position.X, mouse.Position.Y);

                if (!_active && down && !prevDown)
                {
                    float startR = BaseRadius * 1.35f;
                    if (Vector2.Distance(p, _center) <= startR)
                    {
                        _active = true;
                    }
                }
            }

            IsDragging = _active;

            if (_active)
            {
                Scene.SetMouseInputConsumed();

                if (!down)
                {
                    _touchId = -1;
                    _active = false;
                    IsDragging = false;
                    _knob = Vector2.Zero;
                    _lastDx = _lastDy = 0;
                    hero?.StopMovement();
                    return;
                }

                Vector2 v = p - _center;
                float dist = v.Length();
                float clamped = MathHelper.Clamp(dist, 0f, BaseRadius);
                Vector2 dir = dist > 0.0001f ? v / dist : Vector2.Zero;
                _knob = dir * clamped;

                float norm = clamped / BaseRadius;
                if (norm < DeadZone || hero == null)
                {
                    return;
                }

                DriveMovement(hero, dir, nowSec);
            }"""

assert old_joy_upd in src, "VirtualJoystickControl Update block not found"
src = src.replace(old_joy_upd, new_joy_upd, 1)

old_drive = """        private const int ProjectTiles = 8;
        private int _lastDx, _lastDy;      // última direção de tile emitida

        private void DriveMovement(HeroObject hero, Vector2 screenDir)
        {
            // Mapeia direção de TELA -> delta de TILE (iso do MU).
            //   tela-cima (0,-1) -> tile (-1,+1); direita (1,0) -> (+1,+1);
            //   baixo (0,+1) -> (+1,-1); esquerda (-1,0) -> (-1,-1).  (sy p/ baixo positivo)
            float sx = screenDir.X;
            float sy = screenDir.Y;
            Vector2 raw = new(sx + sy, sx - sy);
            if (raw.LengthSquared() < 0.0001f)
                return;

            int dx = Math.Sign(MathF.Round(raw.X * 1.2f));
            int dy = Math.Sign(MathF.Round(raw.Y * 1.2f));
            if (dx == 0 && dy == 0)
                return;

            // Reemite quando a DIREÇÃO muda OU quando a fila do caminho está ACABANDO (≤3
            // tiles restantes). Reemitir ANTES de esvaziar mantém isAboutToMove SEMPRE true —
            // sem isso, o path zerava por 1 frame, _runFrames resetava e a corrida caía pra
            // andar a cada ~6 passos (corre/anda/corre). Alimentar à frente = corrida contínua.
            bool dirChanged = dx != _lastDx || dy != _lastDy;
            // The current WalkerObject API does not expose the internal path queue.
            // Re-emit only when the current movement step has completed; direction
            // changes still re-target immediately.
            bool pathLow = !hero.IsMoving;
            if (!dirChanged && !pathLow)
                return;

            var loc = hero.Location;

            // COLISÃO: o world walkable vem da Scene (o mesmo que o clique-mouse usa em
            // WalkableWorldControl). hero.World nem sempre é o WalkableWorldControl, por
            // isso a versão anterior não bloqueava e o char atravessava tudo.
            var world = Scene?.World as WalkableWorldControl;

            // Projeta na direção do analógico parando no PRIMEIRO tile bloqueado, então o
            // alvo é o último tile caminhável — o char anda contínuo até a parede e para.
            int steps = 0;
            int lastX = (int)loc.X, lastY = (int)loc.Y;
            for (int i = 1; i <= ProjectTiles; i++)
            {
                int nx = (int)loc.X + dx * i;
                int ny = (int)loc.Y + dy * i;
                if (nx < 0 || ny < 0 || nx >= Constants.TERRAIN_SIZE || ny >= Constants.TERRAIN_SIZE)
                    break;
                if (world != null && !world.IsWalkable(new Vector2(nx, ny)))
                    break;
                lastX = nx; lastY = ny; steps++;
            }
            if (steps == 0)
                return; // encostado na parede nessa direção: não emite movimento

            var target = new Vector2(lastX, lastY);
            if (target == loc)
                return;

            _lastDx = dx;
            _lastDy = dy;
            // usePathfinding:true = MESMO A* do clique-mouse. Garante colisão até em
            // diagonais que passam por cantos bloqueados (BuildDirectPath cortava reto e
            // atravessava). O alvo multi-tile mantém movimento contínuo / corrida.
            hero.MoveTo(target, sendToServer: true, usePathfinding: true);
        }"""

new_drive = """        private const int ProjectTiles = 4;
        private int _lastDx, _lastDy;

        private void DriveMovement(HeroObject hero, Vector2 screenDir, double nowSec)
        {
            float sx = screenDir.X;
            float sy = screenDir.Y;
            Vector2 raw = new(sx + sy, sx - sy);
            if (raw.LengthSquared() < 0.0001f)
                return;

            int dx = Math.Sign(MathF.Round(raw.X * 1.2f));
            int dy = Math.Sign(MathF.Round(raw.Y * 1.2f));
            if (dx == 0 && dy == 0)
                return;

            bool dirChanged = dx != _lastDx || dy != _lastDy;
            bool refreshDue = !hero.IsMoving || (nowSec - _lastMoveEmitSec) >= 0.18;
            if (!dirChanged && !refreshDue)
                return;

            var loc = hero.Location;
            var world = Scene?.World as WalkableWorldControl;

            bool TryProject(int tryDx, int tryDy, out Vector2 projected)
            {
                projected = loc;
                if (tryDx == 0 && tryDy == 0) return false;
                int steps = 0;
                int lastX = (int)loc.X, lastY = (int)loc.Y;
                for (int i = 1; i <= ProjectTiles; i++)
                {
                    int nx = (int)loc.X + tryDx * i;
                    int ny = (int)loc.Y + tryDy * i;
                    if (nx < 0 || ny < 0 || nx >= Constants.TERRAIN_SIZE || ny >= Constants.TERRAIN_SIZE)
                        break;
                    if (world != null && !world.IsWalkable(new Vector2(nx, ny)))
                        break;
                    lastX = nx; lastY = ny; steps++;
                }
                if (steps == 0) return false;
                projected = new Vector2(lastX, lastY);
                return projected != loc;
            }

            // Primary direction + smooth wall-sliding along X/Y axes if corner/wall is blocked
            Vector2 target;
            int usedDx = dx, usedDy = dy;
            if (!TryProject(dx, dy, out target))
            {
                bool preferX = MathF.Abs(raw.X) >= MathF.Abs(raw.Y);
                if (preferX && TryProject(dx, 0, out target)) { usedDy = 0; }
                else if (!preferX && TryProject(0, dy, out target)) { usedDx = 0; }
                else if (TryProject(dx, 0, out target)) { usedDy = 0; }
                else if (TryProject(0, dy, out target)) { usedDx = 0; }
                else return;
            }

            _lastDx = usedDx;
            _lastDy = usedDy;
            _lastMoveEmitSec = nowSec;
            hero.MoveTo(target, sendToServer: true, usePathfinding: true);
        }"""

assert old_drive in src, "VirtualJoystickControl DriveMovement not found"
src = src.replace(old_drive, new_drive, 1)

src = src.replace(
    "int marginBottom = 56;",
    "int marginBottom = 94;",
    1
)

with open("Client.Main/Controls/UI/Game/Hud/Classic/VirtualJoystickControl.cs", "w", encoding="utf-8") as f:
    f.write(src)

# ------------------------------------------------------------------
# 9. TouchActionButtonsControl.cs: Auto-Fill Learned Skills + Clean 4-Slot Arc + Multi-Touch + TGT/LOOT/AUTO (No Reset Clutter!)
# ------------------------------------------------------------------
with open("Client.Main/Controls/UI/Game/Hud/Classic/TouchActionButtonsControl.cs", "r", encoding="utf-8") as f:
    src = f.read()

src = src.replace(
    "using Microsoft.Xna.Framework.Input;",
    "using Microsoft.Xna.Framework.Input;\nusing Microsoft.Xna.Framework.Input.Touch;\nusing Client.Main.Core.Models;\nusing Client.Main.Objects;\nusing Client.Main.Objects.Player;",
    1
)

src = src.replace(
    """            int w = 360;
            int h = 380;""",
    """            int w = 400;
            int h = 400;""",
    1
)

old_btn_fields = """        private Rectangle _attackRect;
        private Rectangle _resetRect;
        private readonly Rectangle[] _skillRects = new Rectangle[SkillArc.Length];
        private bool _attackPressed;
        private int _pressedSkill = -1;"""

new_btn_fields = """        private Rectangle _attackRect;
        private Rectangle _resetRect;
        private Rectangle _targetRect;
        private Rectangle _lootRect;
        private Rectangle _autoRect;
        private readonly Rectangle[] _skillRects = new Rectangle[SkillArc.Length];
        private bool _attackPressed;
        private bool _targetPressed;
        private bool _lootPressed;
        private bool _autoPressed;
        private int _pressedSkill = -1;
        private bool _autoBattle;
        private double _autoTimer;
        private double _attackHoldTimer;
        private double _skillSyncTimer;
        private WalkerObject _lockedTarget;
        private int _targetCycleIndex;
        private readonly Dictionary<ushort, double> _lootCooldowns = new();
        private static readonly ScopeObjectType[] MobileDropTypes = { ScopeObjectType.Item, ScopeObjectType.Money };"""
assert old_btn_fields in src
src = src.replace(old_btn_fields, new_btn_fields, 1)

# Lift Attack + Skill Arc cleanly above the 70px Classic MU Bottom Bar
src = src.replace("private const int BottomHudLift = 0;", "private const int BottomHudLift = 74;", 1)
src = src.replace("Y = UiScaler.VirtualSize.Y - h;", "Y = UiScaler.VirtualSize.Y - h - BottomHudLift;", 1)

# Remove floating side TGT/LOOT/AUTO circles (they now live cleanly on the Top Bar like MU Mobile VN!)
old_layout_reset = """            var resetCenter = new Vector2(cornerX + ResetCenter.X, cornerY - ResetCenter.Y);
            _resetRect = CenteredRect(resetCenter, ResetSize / 2f);"""
new_layout_reset = """            _resetRect  = Rectangle.Empty;
            _targetRect = Rectangle.Empty;
            _lootRect   = Rectangle.Empty;
            _autoRect   = Rectangle.Empty;"""
assert old_layout_reset in src
src = src.replace(old_layout_reset, new_layout_reset, 1)

# Clean VisibleCount: show 4 ergonomic inner slots; expand up to 7 ONLY if player has >4 assigned skills!
old_vis_count = """        private int VisibleCount =>
            System.Math.Min(SkillArc.Length, (Scene as GameScene)?.ModernHud?.VisibleSkillCount ?? SkillCount);"""
new_vis_count = """        private int VisibleCount
        {
            get
            {
                var skills = Skills;
                int highestAssigned = 0;
                for (int i = 0; i < skills.Count && i < SkillArc.Length; i++)
                {
                    if (skills[i] != null) highestAssigned = i + 1;
                }
                return System.Math.Max(4, System.Math.Min(SkillArc.Length, highestAssigned));
            }
        }"""
assert old_vis_count in src, "VisibleCount not found"
src = src.replace(old_vis_count, new_vis_count, 1)

old_update_block = """            var mouse = MuGame.Instance.UiMouseState;
            var prev = MuGame.Instance.PrevUiMouseState;
            bool down = mouse.LeftButton == ButtonState.Pressed;
            bool justPressed = down && prev.LeftButton == ButtonState.Released;
            var p = new Point(mouse.Position.X, mouse.Position.Y);

            _attackPressed = down && _attackRect.Contains(p);
            _pressedSkill = -1;

            var skills = Skills;
            // Skills têm prioridade de toque sobre o ataque (ficam por cima no arco).
            int hitSkill = -1;
            int visible = VisibleCount;
            for (int i = 0; i < _skillRects.Length && i < visible; i++)
            {
                if (_skillRects[i].Contains(p)) { hitSkill = i; break; }
            }
            if (down && hitSkill >= 0) _pressedSkill = hitSkill;

            if (justPressed && hitSkill >= 0)
            {
                Scene.SetMouseInputConsumed();
                SkillEntryState skill = hitSkill < skills.Count ? skills[hitSkill] : null;
                if (skill != null)
                    CastSkill(gs, skill);
                else
                    gs.ModernHud?.BeginSkillAssignment(hitSkill);
            }
            else if (justPressed && _resetRect.Contains(p))
            {
                Scene.SetMouseInputConsumed();
                gs.ModernHud?.ResetActiveSkillSet();
            }
            else if (justPressed && _attackRect.Contains(p))
            {
                Scene.SetMouseInputConsumed();
                DoAttack(gs);
            }
            else if (down && (_attackRect.Contains(p) || _resetRect.Contains(p) || hitSkill >= 0))
            {
                Scene.SetMouseInputConsumed();
            }
        }

        private void DoAttack(GameScene gs)
        {
            var target = FindNearestMonster(gs);
            if (target != null)
                gs.Hero.Attack(target);
        }

        private void CastSkill(GameScene gs, SkillEntryState skill)
        {
            var target = FindNearestMonster(gs);
            gs.SkillController?.CastSkillFromHotbar(skill, target);
        }

        private static MonsterObject FindNearestMonster(GameScene gs)
        {
            var world = gs.World;
            var hero = gs.Hero;
            if (world?.Monsters == null || hero == null)
                return null;
            MonsterObject nearest = null;
            float best = float.MaxValue;
            var hloc = hero.Location;
            var monsters = world.Monsters;
            for (int i = 0; i < monsters.Count; i++)
            {
                var m = monsters[i];
                if (m == null || m.IsDead || m.IsSummoned || m.World != world) continue;
                float d = Vector2.DistanceSquared(hloc, m.Location);
                if (d < best) { best = d; nearest = m; }
            }
            return nearest;
        }"""

new_update_block = """            double now = gameTime.TotalGameTime.TotalSeconds;

            // Smart Auto-Populate: automatically place newly learned skills into empty hotbar slots!
            if (now - _skillSyncTimer >= 1.0)
            {
                _skillSyncTimer = now;
                AutoPopulateLearnedSkills(gs);
            }

            if (_lockedTarget != null && (IsTargetDead(_lockedTarget) || _lockedTarget.World != gs.World || gs.Hero == null ||
                (_lockedTarget is PlayerObject lockedPl && (!Constants.MobilePkMode || ReferenceEquals(lockedPl, gs.Hero))) ||
                Vector2.DistanceSquared(gs.Hero.Location, _lockedTarget.Location) > 18f * 18f))
            {
                _lockedTarget = null;
            }

            if (gs.MouseHoverObject is MonsterObject hoveredMonster && !hoveredMonster.IsDead && !hoveredMonster.IsSummoned)
            {
                _lockedTarget = hoveredMonster;
            }
            else if (Constants.MobilePkMode && gs.MouseHoverObject is PlayerObject hoveredPlayer &&
                     !ReferenceEquals(hoveredPlayer, gs.Hero) && !hoveredPlayer.IsDead &&
                     MuGame.Network?.GetPartyManager()?.IsMember(hoveredPlayer.NetworkId) != true)
            {
                _lockedTarget = hoveredPlayer;
            }

            _attackPressed = false;
            _targetPressed = false;
            _lootPressed = false;
            _autoPressed = false;
            _pressedSkill = -1;

            var skills = Skills;
            int visible = VisibleCount;
            bool consumedAny = false;

            void ProcessPointer(Point p, bool justPressed, bool isHeld)
            {
                int hitSkill = -1;
                for (int i = 0; i < _skillRects.Length && i < visible; i++)
                {
                    if (_skillRects[i].Contains(p)) { hitSkill = i; break; }
                }

                if (hitSkill >= 0)
                {
                    if (isHeld) _pressedSkill = hitSkill;
                    consumedAny = true;
                    if (justPressed)
                    {
                        SkillEntryState skill = hitSkill < skills.Count ? skills[hitSkill] : null;
                        if (skill != null)
                            CastSkill(gs, skill);
                        else
                            gs.ModernHud?.BeginSkillAssignment(hitSkill);
                    }
                    return;
                }

                if (_attackRect.Contains(p))
                {
                    if (isHeld) _attackPressed = true;
                    consumedAny = true;
                    if (justPressed)
                    {
                        DoAttack(gs);
                        _attackHoldTimer = now;
                    }
                    return;
                }

                if (_targetRect.Contains(p))
                {
                    if (isHeld) _targetPressed = true;
                    consumedAny = true;
                    if (justPressed) CycleTarget(gs);
                    return;
                }

                if (_lootRect.Contains(p))
                {
                    if (isHeld) _lootPressed = true;
                    consumedAny = true;
                    if (justPressed) TryLootNearest(gs, 8f, now);
                    return;
                }

                if (_autoRect.Contains(p))
                {
                    if (isHeld) _autoPressed = true;
                    consumedAny = true;
                    if (justPressed)
                    {
                        _autoBattle = !_autoBattle;
                        _autoTimer = 0;
                    }
                    return;
                }
            }

            var touches = MuGame.Instance.Touch;
            if (touches.Count > 0)
            {
                for (int i = 0; i < touches.Count; i++)
                {
                    var t = touches[i];
                    bool isHeld = t.State == TouchLocationState.Pressed || t.State == TouchLocationState.Moved;
                    if (!isHeld) continue;
                    var vp = UiScaler.ToVirtual(t.Position);
                    ProcessPointer(new Point((int)vp.X, (int)vp.Y), t.State == TouchLocationState.Pressed, true);
                }
            }
            else
            {
                var mouse = MuGame.Instance.UiMouseState;
                var prev = MuGame.Instance.PrevUiMouseState;
                bool down = mouse.LeftButton == ButtonState.Pressed;
                bool justPressed = down && prev.LeftButton == ButtonState.Released;
                if (down)
                {
                    ProcessPointer(new Point(mouse.Position.X, mouse.Position.Y), justPressed, true);
                }
            }

            if (consumedAny)
            {
                Scene.SetMouseInputConsumed();
            }

            if (_attackPressed && now - _attackHoldTimer >= 0.28)
            {
                _attackHoldTimer = now;
                DoAttack(gs);
            }

            if (_autoBattle && !VirtualJoystickControl.IsDragging && now - _autoTimer >= 0.35)
            {
                _autoTimer = now;
                if (!TryLootNearest(gs, 4.5f, now))
                {
                    var target = ResolveTarget(gs, 14f);
                    if (target != null)
                    {
                        SkillEntryState autoSkill = null;
                        for (int i = 0; i < skills.Count && i < visible; i++)
                        {
                            var s = skills[i];
                            if (s != null && global::Client.Main.Core.Client.SkillManager.MeetsDemandConditions(s.SkillId))
                            {
                                autoSkill = s;
                                break;
                            }
                        }

                        if (autoSkill != null)
                        {
                            if (target is PlayerObject autoPl)
                            {
                                if (!(gs.SkillController?.CastSkillOnPlayer(autoSkill, autoPl) ?? false))
                                    gs.Hero?.Attack(autoPl);
                            }
                            else if (target is MonsterObject autoMob)
                            {
                                gs.SkillController?.CastSkillFromHotbar(autoSkill, autoMob);
                            }
                        }
                        else if (target is PlayerObject autoPlMelee)
                        {
                            gs.Hero?.Attack(autoPlMelee);
                        }
                        else if (target is MonsterObject autoMobMelee)
                        {
                            gs.Hero?.Attack(autoMobMelee);
                        }
                    }
                }
            }
        }

        private static void AutoPopulateLearnedSkills(GameScene gs)
        {
            var hud = gs.ModernHud;
            var charState = MuGame.Network?.GetCharacterState();
            if (hud == null || charState == null) return;

            var hotbar = hud.HotbarSkills;
            int assignedCount = 0;
            for (int i = 0; i < hotbar.Count && i < SkillCount; i++)
            {
                if (hotbar[i] != null) assignedCount++;
            }
            if (assignedCount >= SkillCount) return;

            foreach (var learned in charState.GetSkills())
            {
                if (learned == null || learned.SkillId == 0) continue;
                if (hud.IsSkillOnHotbar(learned.SkillId)) continue;
                hud.AssignSkillToHotbar(learned);
                assignedCount++;
                if (assignedCount >= SkillCount) break;
            }
        }

        private void DoAttack(GameScene gs)
        {
            var target = ResolveTarget(gs, 16f);
            if (target is PlayerObject enemyPlayer)
                gs.Hero?.Attack(enemyPlayer);
            else if (target is MonsterObject monster)
                gs.Hero?.Attack(monster);
        }

        private void CastSkill(GameScene gs, SkillEntryState skill)
        {
            var target = ResolveTarget(gs, 16f);
            if (target is PlayerObject enemyPlayer)
            {
                if (!(gs.SkillController?.CastSkillOnPlayer(skill, enemyPlayer) ?? false))
                    gs.SkillController?.CastSkillFromHotbar(skill, null);
            }
            else
            {
                gs.SkillController?.CastSkillFromHotbar(skill, target as MonsterObject);
            }
        }

        private static bool IsTargetDead(WalkerObject w)
            => w == null || (w is MonsterObject m ? m.IsDead : (w is PlayerObject p && p.IsDead));

        private WalkerObject ResolveTarget(GameScene gs, float maxRange)
        {
            if (_lockedTarget != null && !IsTargetDead(_lockedTarget) && _lockedTarget.World == gs.World && gs.Hero != null)
            {
                if (_lockedTarget is PlayerObject lp && (!Constants.MobilePkMode || ReferenceEquals(lp, gs.Hero)))
                {
                    _lockedTarget = null;
                }
                else if (Vector2.DistanceSquared(gs.Hero.Location, _lockedTarget.Location) <= maxRange * maxRange)
                {
                    return _lockedTarget;
                }
            }
            if (Constants.MobilePkMode)
            {
                var enemyPlayer = FindNearestEnemyPlayer(gs, maxRange);
                if (enemyPlayer != null)
                {
                    _lockedTarget = enemyPlayer;
                    return _lockedTarget;
                }
            }
            _lockedTarget = FindNearestMonster(gs, maxRange);
            return _lockedTarget;
        }

        private static PlayerObject FindNearestEnemyPlayer(GameScene gs, float maxRange = 16f)
        {
            var world = gs.World;
            var hero = gs.Hero;
            if (world?.Players == null || hero == null)
                return null;
            var party = MuGame.Network?.GetPartyManager();
            PlayerObject nearest = null;
            float best = maxRange * maxRange;
            var hloc = hero.Location;
            var players = world.Players;
            for (int i = 0; i < players.Count; i++)
            {
                var p = players[i];
                if (p == null || ReferenceEquals(p, hero) || p.IsDead || p.World != world) continue;
                if (party != null && party.IsMember(p.NetworkId)) continue;
                float d = Vector2.DistanceSquared(hloc, p.Location);
                if (d < best) { best = d; nearest = p; }
            }
            return nearest;
        }

        private void CycleTarget(GameScene gs)
        {
            var world = gs.World;
            var hero = gs.Hero;
            if (world == null || hero == null)
                return;

            var hloc = hero.Location;
            var nearby = new List<(WalkerObject w, float distSq)>();
            float maxSq = 16f * 16f;

            if (Constants.MobilePkMode && world.Players != null)
            {
                var party = MuGame.Network?.GetPartyManager();
                var players = world.Players;
                for (int i = 0; i < players.Count; i++)
                {
                    var p = players[i];
                    if (p == null || ReferenceEquals(p, hero) || p.IsDead || p.World != world) continue;
                    if (party != null && party.IsMember(p.NetworkId)) continue;
                    float d = Vector2.DistanceSquared(hloc, p.Location);
                    if (d <= maxSq) nearby.Add((p, d));
                }
            }

            if (world.Monsters != null)
            {
                var monsters = world.Monsters;
                for (int i = 0; i < monsters.Count; i++)
                {
                    var m = monsters[i];
                    if (m == null || m.IsDead || m.IsSummoned || m.World != world) continue;
                    float d = Vector2.DistanceSquared(hloc, m.Location);
                    if (d <= maxSq) nearby.Add((m, d));
                }
            }

            if (nearby.Count == 0)
            {
                _lockedTarget = null;
                return;
            }

            nearby.Sort((a, b) => a.distSq.CompareTo(b.distSq));
            int currentIdx = -1;
            if (_lockedTarget != null)
            {
                for (int i = 0; i < nearby.Count; i++)
                {
                    if (ReferenceEquals(nearby[i].w, _lockedTarget)) { currentIdx = i; break; }
                }
            }

            _targetCycleIndex = (currentIdx + 1) % nearby.Count;
            _lockedTarget = nearby[_targetCycleIndex].w;
        }

        private bool TryLootNearest(GameScene gs, float maxRange, double nowSec)
        {
            var hero = gs.Hero;
            var network = MuGame.Network;
            if (hero == null || network == null) return false;

            var scope = network.GetScopeManager();
            if (scope == null) return false;

            ScopeObject best = null;
            float bestDist = float.MaxValue;
            foreach (var type in MobileDropTypes)
            {
                foreach (var drop in scope.GetScopeItems(type))
                {
                    if (drop.PositionX == 0 && drop.PositionY == 0) continue;
                    if (_lootCooldowns.TryGetValue(drop.Id, out double until) && nowSec < until) continue;
                    float dist = Vector2.Distance(hero.Location, new Vector2(drop.PositionX, drop.PositionY));
                    if (dist <= maxRange && dist < bestDist)
                    {
                        best = drop;
                        bestDist = dist;
                    }
                }
            }

            if (best == null) return false;

            if (bestDist > 2.2f)
            {
                hero.MoveTo(new Vector2(best.PositionX, best.PositionY), sendToServer: true, usePathfinding: true);
                return true;
            }

            _lootCooldowns[best.Id] = nowSec + 1.8;
            var state = network.GetCharacterState();
            state.SetPendingPickupRawId(best.RawId);
            if (best is ItemScopeObject item)
                state.StashPickedItem(item.ItemData.ToArray());
            _ = network.GetCharacterService().SendPickupItemRequestAsync(best.RawId, network.TargetVersion);
            return true;
        }

        private static MonsterObject FindNearestMonster(GameScene gs, float maxRange = 20f)
        {
            var world = gs.World;
            var hero = gs.Hero;
            if (world?.Monsters == null || hero == null)
                return null;
            MonsterObject nearest = null;
            float best = maxRange * maxRange;
            var hloc = hero.Location;
            var monsters = world.Monsters;
            for (int i = 0; i < monsters.Count; i++)
            {
                var m = monsters[i];
                if (m == null || m.IsDead || m.IsSummoned || m.World != world) continue;
                float d = Vector2.DistanceSquared(hloc, m.Location);
                if (d < best) { best = d; nearest = m; }
            }
            return nearest;
        }

        public bool IsAutoBattleActive => _autoBattle;
        public bool HasLockedTarget => _lockedTarget != null && !IsTargetDead(_lockedTarget);

        public void ToggleAutoBattle()
        {
            _autoBattle = !_autoBattle;
            _autoTimer = 0;
        }

        public void TriggerQuickLoot()
        {
            if (Scene is GameScene gs)
            {
                double now = MuGame.Instance?.GameTime?.TotalGameTime.TotalSeconds ?? 0;
                TryLootNearest(gs, 8f, now);
            }
        }

        public void TriggerCycleTarget()
        {
            if (Scene is GameScene gs)
                CycleTarget(gs);
        }"""

assert old_update_block in src
src = src.replace(old_update_block, new_update_block, 1)

# Hide Reset circle draw cleanly when _resetRect is empty
src = src.replace(
    "if (pixel != null)\n            {\n                var midR = Mid(_resetRect);",
    "if (pixel != null && _resetRect.Width > 0)\n            {\n                var midR = Mid(_resetRect);",
    1
)

old_draw_end = """            // Restaura o batch padrão da cena (PointClamp) pros próximos controles.
            sb.End();"""

new_draw_end = """            // Draw crisp "Attack" label over the main red Attack button + Target pill right beneath the Top Bar
            if (pixel != null)
            {
                float ua = MasterAlpha;
                var font = GraphicsManager.Instance?.Font;
                if (font != null && _attackRect.Width > 0)
                {
                    var ac = Mid(_attackRect);
                    string atkTxt = "Đánh";
                    var asz = font.MeasureString(atkTxt);
                    float asc = MathF.Min(0.82f, (_attackRect.Width - 16f) / MathF.Max(1f, asz.X));
                    var apos = new Vector2(ac.X - asz.X * asc / 2f, ac.Y - asz.Y * asc / 2f);
                    sb.DrawString(font, atkTxt, apos + new Vector2(1.5f, 1.5f), Color.Black * (0.9f * ua), 0f, Vector2.Zero, asc, SpriteEffects.None, 0f);
                    sb.DrawString(font, atkTxt, apos, Color.White * ua, 0f, Vector2.Zero, asc, SpriteEffects.None, 0f);
                }

                if (_lockedTarget != null && !IsTargetDead(_lockedTarget) && _lockedTarget.World == gs.World && font != null)
                {
                    bool isPkTarget = _lockedTarget is PlayerObject;
                    string rawName = _lockedTarget is PlayerObject tp
                        ? (tp.Name ?? "Player")
                        : (_lockedTarget.DisplayName ?? "Monster");
                    var sbName = new System.Text.StringBuilder(isPkTarget ? "[PK] " : "MỤC TIÊU: ");
                    foreach (char ch in rawName)
                    {
                        if ((ch >= 32 && ch <= 126) || (ch >= 0x00A0 && ch <= 0x017F) || (ch >= 0x01A0 && ch <= 0x01B0) || (ch >= 0x1EA0 && ch <= 0x1EF9)) sbName.Append(ch);
                    }
                    string label = sbName.ToString();
                    int pillW = 260;
                    int pillH = 26;
                    int pillX = (UiScaler.VirtualSize.X - pillW) / 2;
                    int pillY = 44;
                    var pillRect = new Rectangle(pillX, pillY, pillW, pillH);
                    Color pillBg = isPkTarget ? new Color(62, 12, 14) : new Color(24, 10, 10);
                    Color pillBorder = isPkTarget ? new Color(255, 86, 86) : new Color(235, 175, 60);
                    sb.Draw(pixel, pillRect, pillBg * (0.86f * ua));
                    sb.Draw(pixel, new Rectangle(pillX, pillY, pillW, 1), pillBorder * ua);
                    sb.Draw(pixel, new Rectangle(pillX, pillY + pillH - 1, pillW, 1), pillBorder * ua);
                    sb.Draw(pixel, new Rectangle(pillX, pillY, 1, pillH), pillBorder * ua);
                    sb.Draw(pixel, new Rectangle(pillX + pillW - 1, pillY, 1, pillH), pillBorder * ua);
                    var mSize = font.MeasureString(label);
                    float scale = MathF.Min(0.75f, (pillW - 14f) / MathF.Max(1f, mSize.X));
                    var tPos = new Vector2(pillX + (pillW - mSize.X * scale) / 2f, pillY + (pillH - mSize.Y * scale) / 2f);
                    sb.DrawString(font, label, tPos + Vector2.One, Color.Black * (0.9f * ua), 0f, Vector2.Zero, scale, SpriteEffects.None, 0f);
                    sb.DrawString(font, label, tPos, (isPkTarget ? new Color(255, 165, 165) : new Color(255, 224, 130)) * ua, 0f, Vector2.Zero, scale, SpriteEffects.None, 0f);
                }
            }

            // Restaura o batch padrão da cena (PointClamp) pros próximos controles.
            sb.End();"""
assert old_draw_end in src
src = src.replace(old_draw_end, new_draw_end, 1)

old_draw_disc = "        private static void DrawDisc(SpriteBatch sb, Texture2D pixel, Vector2 c, float r, Color color)"
new_draw_disc = """        private static void DrawMobileUtilityButton(
            SpriteBatch sb, Texture2D pixel, SpriteFont font, Rectangle rect,
            string label, Color accent, bool pressed, bool active, float alpha)
        {
            var r = pressed ? Shrink(rect, 3) : rect;
            var center = Mid(r);
            float rad = r.Width / 2f;
            DrawDisc(sb, pixel, center, rad, accent * ((active ? 0.92f : 0.72f) * alpha));
            DrawDisc(sb, pixel, center, rad - 2.5f, (active ? new Color(18, 42, 24) : new Color(16, 18, 24)) * (0.88f * alpha));
            if (font != null)
            {
                var sz = font.MeasureString(label);
                float sc = MathF.Min(0.76f, (r.Width - 10f) / MathF.Max(1f, sz.X));
                var pos = new Vector2(center.X - sz.X * sc / 2f, center.Y - sz.Y * sc / 2f);
                sb.DrawString(font, label, pos + Vector2.One, Color.Black * (0.85f * alpha), 0f, Vector2.Zero, sc, SpriteEffects.None, 0f);
                sb.DrawString(font, label, pos, accent * alpha, 0f, Vector2.Zero, sc, SpriteEffects.None, 0f);
            }
        }

        private static void DrawDisc(SpriteBatch sb, Texture2D pixel, Vector2 c, float r, Color color)"""
assert old_draw_disc in src
src = src.replace(old_draw_disc, new_draw_disc, 1)

with open("Client.Main/Controls/UI/Game/Hud/Classic/TouchActionButtonsControl.cs", "w", encoding="utf-8") as f:
    f.write(src)

# ------------------------------------------------------------------
# 9a-bis. ModernBottomHud.cs: Expose public TriggerPotionSlot for Classic BottomBar!
# ------------------------------------------------------------------
with open("Client.Main/Controls/UI/Game/Hud/ModernBottomHud.cs", "r", encoding="utf-8") as f:
    src = f.read()
old_consume = "        private void ConsumePotionInSlot(int slotIndex)"
new_consume = "        public void TriggerPotionSlot(int slotIndex) => ConsumePotionInSlot(slotIndex);\n\n        private void ConsumePotionInSlot(int slotIndex)"
assert old_consume in src, "ModernBottomHud ConsumePotionInSlot not found"
src = src.replace(old_consume, new_consume, 1)
with open("Client.Main/Controls/UI/Game/Hud/ModernBottomHud.cs", "w", encoding="utf-8") as f:
    f.write(src)

# ------------------------------------------------------------------
# 9b. GameScene.cs: Expose HUD controls + move Ping to bottom-right & hide redundant top overlays
# ------------------------------------------------------------------
with open("Client.Main/Scenes/GameScene.cs", "r", encoding="utf-8") as f:
    src = f.read()
src = src.replace(
    "public PauseMenuControl PauseMenu => _pauseMenu;",
    "public PauseMenuControl PauseMenu => _pauseMenu;\n        internal CharacterInfoWindowControl CharacterInfoWindow => _characterInfoWindow;\n        internal ChatInputBoxControl ChatInput => _chatInput;\n        internal TouchActionButtonsControl ClassicTouchActions => _classicTouchActions;\n        internal SkillImprintControl ClassicSkillImprint => _classicSkillImprint;\n        internal PotionImprintControl ClassicPotionImprint => _classicPotionImprint;\n        internal BottomBarControl ClassicBottomBar => _classicBottomBar;",
    1
)
# Hide FPS clutter and place Ping neatly right above the bottom-right bar (like MU Mobile VN!)
old_fps_ping = """            _fpsLabel = new LabelControl
            {
                Text = "FPS: --",
                Align = ControlAlign.Top | ControlAlign.Right,
                Margin = new Margin { Top = 5, Right = 5 },
                FontSize = 10,
                TextColor = Color.LightGreen
            };
            Controls.Add(_fpsLabel);

            _pingLabel = new LabelControl
            {
                Text = "Ping: --",
                Align = ControlAlign.Top | ControlAlign.Right,
                Margin = new Margin { Top = 22, Right = 5 },
                FontSize = 10,
                TextColor = Color.White
            };
            Controls.Add(_pingLabel);"""

new_fps_ping = """            _fpsLabel = new LabelControl
            {
                Text = "FPS: --",
                Align = ControlAlign.Top | ControlAlign.Right,
                Margin = new Margin { Top = 42, Right = 8 },
                FontSize = 9,
                TextColor = Color.LightGreen,
                Visible = false
            };
            Controls.Add(_fpsLabel);

            _pingLabel = new LabelControl
            {
                Text = "Ping -- ms",
                Align = ControlAlign.Top | ControlAlign.Right,
                Margin = new Margin { Top = 42, Right = 10 },
                FontSize = 10,
                TextColor = new Color(135, 205, 245)
            };
            Controls.Add(_pingLabel);"""
assert old_fps_ping in src, "GameScene _fpsLabel/_pingLabel block not found"
src = src.replace(old_fps_ping, new_fps_ping, 1)

# Hide redundant CurrentLocationControl when Classic Top Bar is active (Top Bar already shows MapName (X:Y)!)
old_loc_add = """            _currentLocationControl = new CurrentLocationControl(characterState);
            Controls.Add(_currentLocationControl);"""
new_loc_add = """            _currentLocationControl = new CurrentLocationControl(characterState);
            if (UiThemeManager.CurrentId == UiThemeId.Classic) _currentLocationControl.Visible = false;
            Controls.Add(_currentLocationControl);"""
assert old_loc_add in src, "GameScene _currentLocationControl add not found"
src = src.replace(old_loc_add, new_loc_add, 1)

# Raise classic chat log slightly so it sits cleanly above the 72px bottom bar
old_chat_classic = """            if (classic)
            {
                _chatLog.X = 12;
                _chatLog.Y = UiScaler.VirtualSize.Y - UiThemeManager.Current.Metrics.ChatInputSize.Y
                    - Math.Max(1, _chatLog.ViewSize.Y) - 10;
                _chatInput.X = 12;
                _chatInput.Y = UiScaler.VirtualSize.Y - UiThemeManager.Current.Metrics.ChatInputSize.Y - 8;
            }"""
new_chat_classic = """            if (classic)
            {
                _chatLog.X = 196;
                _chatLog.Y = UiScaler.VirtualSize.Y - 78 - Math.Max(1, _chatLog.ViewSize.Y);
                int cw = Math.Max(420, _chatInput.ViewSize.X);
                _chatInput.X = Math.Max(8, (UiScaler.VirtualSize.X - cw) / 2);
                _chatInput.Y = 52;
            }"""
assert old_chat_classic in src, "GameScene ApplyChatThemeLayout classic block not found"
src = src.replace(old_chat_classic, new_chat_classic, 1)

# Preload Inventory assets & content during classic warm-up so TUI opens instantaneously!
old_classic_warmup = """                    _classicTouchMenu?.Load() ?? Task.CompletedTask);"""
new_classic_warmup = """                    _classicTouchMenu?.Load() ?? Task.CompletedTask,
                    _inventoryControl?.EnsureSeason6AssetsAsync() ?? Task.CompletedTask,
                    Client.Main.Controls.UI.Ornate.OrnateAssets.PreloadAsync(Client.Main.Controls.UI.Ornate.OrnateItemUi.PreloadPaths),
                    Client.Main.Controls.UI.Ornate.OrnateAssets.PreloadAsync(new[] { "Hud/bar", "Hud/orb_ring", "Hud/slot", "Hud/slot_active", "Hud/liquid", "Icons/character", "Icons/inventory", "Icons/server", "Icons/guild", "Icons/friends", "Icons/settings", "Emblems/guild", "Emblems/friends", "Emblems/class_wizard", "Emblems/class_knight", "Emblems/class_elf", "Emblems/class_gladiator", "Emblems/class_lord", "Emblems/class_summoner", "Emblems/class_fighter" }));
                _inventoryControl?.Preload();"""
assert old_classic_warmup in src, "GameScene EnsureClassicAssetsAsync tail not found"
src = src.replace(old_classic_warmup, new_classic_warmup, 1)

with open("Client.Main/Scenes/GameScene.cs", "w", encoding="utf-8") as f:
    f.write(src)

# ------------------------------------------------------------------
# 9c. TouchMenuControl.cs -> Clean Zero-Duplicate Top Bar
#     Left: [Name Lv RS] [Auto] [Loot] [TGT]   Right: [3D] [MapName(X:Y)] [MENU]
# ------------------------------------------------------------------
top_bar_cs = r'''using System;
using Client.Main.Controllers;
using Client.Main.Controls.UI;
using Client.Main.Core.Client;
using Client.Main.Core.Utilities;
using Client.Main.Graphics;
using Client.Main.Helpers;
using Client.Main.Models;
using Client.Main.Scenes;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using Microsoft.Xna.Framework.Input;
using Microsoft.Xna.Framework.Input.Touch;

namespace Client.Main.Controls.UI.Game.Hud
{
    /// <summary>
    /// MU Phuong Hoang v3.3 — Clean Zero-Duplicate Top Bar:
    /// Left:  [Player Badge (display only)] [Auto] [Loot] [TGT]
    /// Right: [3D] [MapName(X:Y)] [MENU]
    /// </summary>
    public sealed class TouchMenuControl : UIControl
    {
        public TouchActionButtonsControl HotbarToHide { get; set; }
        public SkillImprintControl ImprintPanel { get; set; }
        public PotionImprintControl PotionPanel { get; set; }
        public void Close() { }

        private const int BarHeight = 38;
        private Rectangle _infoRect;
        private Rectangle _autoRect;
        private Rectangle _lootRect;
        private Rectangle _tgtRect;
        private Rectangle _pkRect;
        private Rectangle _camRect;
        private Rectangle _mapRect;
        private Rectangle _menuRect;

        private int _camPresetIndex = 1;
        private static readonly float[] CamFovPresets = { 35f, 42f, 50f };
        private bool _touchWasDown;
        private int _pressedId = -1;

        public TouchMenuControl()
        {
            Interactive = true;
            AutoViewSize = false;
            LayoutRects();
        }

        private void LayoutRects()
        {
            int w = Math.Max(640, UiScaler.VirtualSize.X);
            ControlSize = new Point(w, BarHeight);
            ViewSize = ControlSize;
            X = 0;
            Y = 0;

            int y = 4;
            int h = BarHeight - 8;
            int infoW = Math.Clamp(w - 640, 140, 236);
            _infoRect = new Rectangle(6, y, infoW, h);
            _autoRect = new Rectangle(_infoRect.Right + 6, y, 68, h);
            _lootRect = new Rectangle(_autoRect.Right + 5, y, 54, h);
            _tgtRect  = new Rectangle(_lootRect.Right + 5, y, 50, h);
            _pkRect   = new Rectangle(_tgtRect.Right  + 5, y, 66, h);

            _menuRect = new Rectangle(w - 66,  y, 60,  h);
            _mapRect  = new Rectangle(w - 266, y, 194, h);
            _camRect  = new Rectangle(w - 320, y, 48,  h);
        }

        public override void Update(GameTime gameTime)
        {
            base.Update(gameTime);
            if (!Visible || Status != GameControlStatus.Ready)
                return;

            LayoutRects();

            if (HotbarToHide != null)
            {
                bool hideBar = ImprintPanel?.Visible == true || PotionPanel?.Visible == true;
                HotbarToHide.Visible = !hideBar;
            }

            if (Scene is not GameScene gs)
                return;

            Point tapPoint = Point.Zero;
            bool justPressed = false;
            bool isDown = false;

            var touches = MuGame.Instance.Touch;
            if (touches.Count > 0)
            {
                for (int i = 0; i < touches.Count; i++)
                {
                    var t = touches[i];
                    if (t.State == TouchLocationState.Pressed || t.State == TouchLocationState.Moved)
                    {
                        var vp = UiScaler.ToVirtual(t.Position);
                        var pt = new Point((int)vp.X, (int)vp.Y);
                        if (pt.Y <= BarHeight + 2)
                        {
                            tapPoint = pt;
                            isDown = true;
                            if (t.State == TouchLocationState.Pressed && !_touchWasDown)
                                justPressed = true;
                            break;
                        }
                    }
                }
                _touchWasDown = isDown;
            }
            else
            {
                _touchWasDown = false;
                var mouse = MuGame.Instance.UiMouseState;
                var prev = MuGame.Instance.PrevUiMouseState;
                if (mouse.Position.Y <= BarHeight + 2)
                {
                    isDown = mouse.LeftButton == ButtonState.Pressed;
                    justPressed = isDown && prev.LeftButton == ButtonState.Released;
                    tapPoint = new Point(mouse.Position.X, mouse.Position.Y);
                }
            }

            _pressedId = -1;
            if (!isDown) return;

            Scene.SetMouseInputConsumed();
            int hit = HitTest(tapPoint);
            if (hit >= 0)
            {
                _pressedId = hit;
                if (justPressed)
                    ExecuteAction(gs, hit);
            }
        }

        private int HitTest(Point p)
        {
            if (_autoRect.Contains(p)) return 1;
            if (_lootRect.Contains(p)) return 2;
            if (_tgtRect.Contains(p))  return 3;
            if (_pkRect.Contains(p))   return 4;
            if (_camRect.Contains(p))  return 5;
            if (_mapRect.Contains(p))  return 6;
            if (_menuRect.Contains(p)) return 7;
            return -1;
        }

        private void ExecuteAction(GameScene gs, int id)
        {
            switch (id)
            {
                case 1:
                    gs.ClassicTouchActions?.ToggleAutoBattle();
                    break;
                case 2:
                    gs.ClassicTouchActions?.TriggerQuickLoot();
                    break;
                case 3:
                    gs.ClassicTouchActions?.TriggerCycleTarget();
                    break;
                case 4:
                    Constants.MobilePkMode = !Constants.MobilePkMode;
                    SoundController.Instance.PlayBuffer("Sound/iButtonClick.wav");
                    break;
                case 5:
                    _camPresetIndex = (_camPresetIndex + 1) % CamFovPresets.Length;
                    Camera.Instance.FOV = CamFovPresets[_camPresetIndex];
                    break;
                case 6:
                    var map = gs.MoveCommandWindow;
                    if (map != null)
                    {
                        map.ToggleVisibility();
                        if (map.Visible) { map.BringToFront(); Scene.FocusControl = map; }
                    }
                    break;
                case 7:
                    var pause = gs.PauseMenu;
                    if (pause != null)
                    {
                        pause.Visible = !pause.Visible;
                        if (pause.Visible) { pause.BringToFront(); Scene.FocusControl = pause; }
                    }
                    break;
            }
        }

        public override void Draw(GameTime gameTime)
        {
            if (!Visible || Status != GameControlStatus.Ready)
                return;

            var sb = GraphicsManager.Instance?.Sprite;
            var pixel = GraphicsManager.Instance?.Pixel;
            var font = GraphicsManager.Instance?.Font;
            if (sb == null || pixel == null)
                return;

            LayoutRects();
            var gs = Scene as GameScene;
            var st = MuGame.Network?.GetCharacterState();

            SpriteBatchScope? scope = null;
            if (!SpriteBatchScope.BatchIsBegun)
            {
                scope = new SpriteBatchScope(sb, SpriteSortMode.Deferred, BlendState.AlphaBlend,
                    SamplerState.LinearClamp, DepthStencilState.None, null, null, UiScaler.SpriteTransform);
            }

            try
            {
                int w = ControlSize.X;
                sb.Draw(pixel, new Rectangle(0, 0, w, BarHeight), new Color(10, 9, 12) * 0.88f);
                sb.Draw(pixel, new Rectangle(0, BarHeight - 1, w, 1), new Color(145, 115, 66) * 0.85f);

                // Left: Clean Character Status Badge (display-only, no duplicate button!)
                string charName = CleanAscii(st?.Name ?? "Hero");
                int lv = st?.Level ?? 1;
                int rs = st?.Resets ?? 0;
                string infoText = $"{charName}   Lv.{lv}   RS.{rs}";
                sb.Draw(pixel, _infoRect, new Color(18, 16, 22) * 0.92f);
                sb.Draw(pixel, new Rectangle(_infoRect.X, _infoRect.Y, 3, _infoRect.Height), new Color(212, 168, 78));
                sb.Draw(pixel, new Rectangle(_infoRect.X, _infoRect.Bottom - 1, _infoRect.Width, 1), new Color(92, 76, 46) * 0.7f);
                if (font != null)
                {
                    var sz = font.MeasureString(infoText);
                    float sc = MathF.Min(0.66f, (_infoRect.Width - 16f) / MathF.Max(1f, sz.X));
                    float tx = _infoRect.X + 10f;
                    float ty = _infoRect.Y + (_infoRect.Height - sz.Y * sc) / 2f;
                    sb.DrawString(font, infoText, new Vector2(tx + 1f, ty + 1f), Color.Black * 0.9f, 0f, Vector2.Zero, sc, SpriteEffects.None, 0f);
                    sb.DrawString(font, infoText, new Vector2(tx, ty), new Color(246, 232, 198), 0f, Vector2.Zero, sc, SpriteEffects.None, 0f);
                }

                // Combat utility buttons: Auto, Loot, TGT
                bool autoOn = gs?.ClassicTouchActions?.IsAutoBattleActive == true;
                bool tgtOn = gs?.ClassicTouchActions?.HasLockedTarget == true;
                DrawBevelButton(sb, pixel, font, _autoRect, autoOn ? "Auto: BẬT" : "Auto",
                    autoOn ? new Color(26, 78, 40) : new Color(34, 32, 38),
                    autoOn ? new Color(102, 240, 136) : new Color(128, 118, 96),
                    autoOn ? new Color(172, 255, 192) : new Color(236, 230, 218),
                    _pressedId == 1);

                DrawBevelButton(sb, pixel, font, _lootRect, "Nhặt",
                    new Color(32, 36, 44), new Color(116, 140, 168),
                    new Color(180, 226, 255), _pressedId == 2);

                DrawBevelButton(sb, pixel, font, _tgtRect, "Khóa",
                    tgtOn ? new Color(76, 50, 18) : new Color(34, 32, 38),
                    tgtOn ? new Color(248, 192, 76) : new Color(128, 112, 84),
                    tgtOn ? new Color(255, 230, 135) : new Color(226, 210, 178),
                    _pressedId == 3);

                bool pkOn = Constants.MobilePkMode;
                DrawBevelButton(sb, pixel, font, _pkRect, pkOn ? "PK BẬT" : "PK TẮT",
                    pkOn ? new Color(142, 22, 26) : new Color(32, 34, 40),
                    pkOn ? new Color(255, 92, 92) : new Color(112, 118, 128),
                    pkOn ? new Color(255, 220, 220) : new Color(185, 195, 210),
                    _pressedId == 4);

                // Right: 3D Camera, Map(X:Y) [ONLY Map btn], MENU [ONLY Menu btn]
                string camLabel = _camPresetIndex == 0 ? "2D" : _camPresetIndex == 1 ? "3D" : "3D+";
                DrawBevelButton(sb, pixel, font, _camRect, camLabel,
                    new Color(34, 32, 38), new Color(142, 132, 112),
                    Color.White, _pressedId == 5);

                string mapName = CleanAscii(st != null ? MapDatabase.GetMapName(st.MapId) : "Lorencia");
                int px = st?.PositionX ?? 0;
                int py = st?.PositionY ?? 0;
                DrawBevelButton(sb, pixel, font, _mapRect, $"MAP: {mapName} ({px}:{py})",
                    new Color(20, 20, 26), new Color(138, 116, 74),
                    new Color(248, 236, 208), _pressedId == 6);

                DrawBevelButton(sb, pixel, font, _menuRect, "MENU",
                    new Color(44, 30, 24), new Color(172, 132, 76),
                    new Color(255, 224, 152), _pressedId == 7);
            }
            finally
            {
                scope?.Dispose();
            }
        }

        private static void DrawBevelButton(
            SpriteBatch sb, Texture2D pixel, SpriteFont font, Rectangle r,
            string text, Color bg, Color border, Color textColor, bool pressed)
        {
            var rect = pressed ? new Rectangle(r.X + 1, r.Y + 1, Math.Max(1, r.Width - 2), Math.Max(1, r.Height - 2)) : r;
            sb.Draw(pixel, rect, bg * 0.94f);
            sb.Draw(pixel, new Rectangle(rect.X, rect.Y, rect.Width, 1), border);
            sb.Draw(pixel, new Rectangle(rect.X, rect.Bottom - 1, rect.Width, 1), border * 0.7f);
            sb.Draw(pixel, new Rectangle(rect.X, rect.Y, 1, rect.Height), border * 0.85f);
            sb.Draw(pixel, new Rectangle(rect.Right - 1, rect.Y, 1, rect.Height), border * 0.85f);

            if (font == null || string.IsNullOrEmpty(text)) return;
            var sz = font.MeasureString(text);
            float sc = MathF.Min(0.66f, (rect.Width - 10f) / MathF.Max(1f, sz.X));
            float tx = rect.X + (rect.Width - sz.X * sc) / 2f;
            float ty = rect.Y + (rect.Height - sz.Y * sc) / 2f;
            sb.DrawString(font, text, new Vector2(tx + 1f, ty + 1f), Color.Black * 0.9f, 0f, Vector2.Zero, sc, SpriteEffects.None, 0f);
            sb.DrawString(font, text, new Vector2(tx, ty), textColor, 0f, Vector2.Zero, sc, SpriteEffects.None, 0f);
        }

        private static string CleanAscii(string input)
        {
            if (string.IsNullOrEmpty(input)) return string.Empty;
            var sb = new System.Text.StringBuilder(input.Length);
            for (int i = 0; i < input.Length; i++)
            {
                char c = input[i];
                if ((c >= 32 && c <= 126) || (c >= 0x00A0 && c <= 0x017F) || (c >= 0x01A0 && c <= 0x01B0) || (c >= 0x1EA0 && c <= 0x1EF9)) sb.Append(c);
            }
            return sb.ToString();
        }
    }
}
'''

with open("Client.Main/Controls/UI/Game/Hud/Classic/TouchMenuControl.cs", "w", encoding="utf-8") as f:
    f.write(top_bar_cs)

# ------------------------------------------------------------------
# 9c-bis. BottomBarControl.cs -> Clean Zero-Duplicate Classic MU Bottom Bar
#         [3 Potion Slots HP/MP/SD] [HP Orb + SD] [EXP + CHAT|SKILL|MASTER|GUILD|FRIEND] [AG + MP Orb] [NV(+DIEM)|TUI|POT]
# ------------------------------------------------------------------
bottom_bar_cs = r'''using System;
using System.Threading.Tasks;
using Client.Main.Controllers;
using Client.Main.Controls.UI;
using Client.Main.Controls.UI.Game.Inventory;
using Client.Main.Core.Client;
using Client.Main.Core.Utilities;
using Client.Main.Helpers;
using Client.Main.Models;
using Client.Main.Scenes;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using Microsoft.Xna.Framework.Input;
using Microsoft.Xna.Framework.Input.Touch;

namespace Client.Main.Controls.UI.Game.Hud
{
    /// <summary>
    /// MU Phuong Hoang v3.6 — Direct Potion Slots + Map Button + Zero BINH Menu:
    /// Left:   3 Direct Quick-Drink Potion Slots (HP, MP, SD — drag/tap directly from bag!) | Red HP Orb + Gold SD
    /// Center: EXP Bar + 5 Wide Gold Buttons (CHAT, KỸ NĂNG, MASTER, BANG, BẠN BÈ)
    /// Right:  Purple AG + Blue MP Orb | 3 Core Buttons (NV/+ĐIỂM, TÚI ĐỒ, BẢN ĐỒ)
    /// </summary>
    public sealed class BottomBarControl : UIControl
    {
        private const int BarHeight = 70;
        private readonly CharacterState _state;
        private readonly ModernBottomHud _hud;

        private Texture2D _texSlot;
        private Texture2D _texIconStats;
        private Texture2D _texIconBag;
        private Texture2D _texIconMap;
        private UiThemeId _loadedTheme = (UiThemeId)(-1);

        private readonly Rectangle[] _potionRects = new Rectangle[3];
        private Rectangle _hpOrbRect;
        private Rectangle _sdBarRect;
        private Rectangle _expBarRect;
        private readonly Rectangle[] _centerBtnRects = new Rectangle[5];
        private static readonly string[] CenterBtnLabels = { "CHAT", "KỸ NĂNG", "MASTER", "BANG", "BẠN BÈ" };
        private Rectangle _agBarRect;
        private Rectangle _mpOrbRect;
        private readonly Rectangle[] _rightIconRects = new Rectangle[3];
        private static readonly string[] RightIconLabels = { "NV", "TÚI ĐỒ", "BẢN ĐỒ" };

        private bool _touchWasDown;
        private int _pressedZone = -1; // 0..2 potions, 10..14 center, 20..22 right

        public BottomBarControl(CharacterState state, ModernBottomHud hud = null)
        {
            _state = state;
            _hud = hud;
            Interactive = true;
            AutoViewSize = false;
            LayoutBar();
        }

        private void LayoutBar()
        {
            int w = Math.Max(800, UiScaler.VirtualSize.X);
            int h = UiScaler.VirtualSize.Y;
            ControlSize = new Point(w, BarHeight);
            ViewSize = ControlSize;
            X = 0;
            Y = h - BarHeight;

            int top = Y;

            // 1. Left: 3 Direct Quick-Drink Potion Slots (52x52)
            int slotSz = 52;
            int slotGap = 6;
            int sx = 10;
            int sy = top + 9;
            for (int i = 0; i < 3; i++)
                _potionRects[i] = new Rectangle(sx + i * (slotSz + slotGap), sy, slotSz, slotSz);

            // 2. HP Orb + SD Bar
            int hpX = sx + 3 * (slotSz + slotGap) + 6;
            _hpOrbRect = new Rectangle(hpX, top + 3, 64, 64);
            _sdBarRect = new Rectangle(_hpOrbRect.Right + 5, top + 9, 13, 52);

            // 5. Right: 3 Core Icon Slots (58x54) — NV/+ĐIỂM, TÚI ĐỒ, BẢN ĐỒ (removed BÌNH menu!)
            int iconW = 58;
            int iconH = 54;
            int iconGap = 6;
            int rightBlockW = 3 * iconW + 2 * iconGap;
            int rxStart = w - 10 - rightBlockW;
            for (int i = 0; i < 3; i++)
                _rightIconRects[i] = new Rectangle(rxStart + i * (iconW + iconGap), top + 8, iconW, iconH);

            // 4. MP Orb + AG Bar
            int mpX = rxStart - 8 - 64;
            _mpOrbRect = new Rectangle(mpX, top + 3, 64, 64);
            _agBarRect = new Rectangle(_mpOrbRect.X - 5 - 13, top + 9, 13, 52);

            // 3. Center Deck: EXP Bar + 5 Wide Gold-Text Buttons
            int centerX = _sdBarRect.Right + 10;
            int centerW = Math.Max(250, _agBarRect.X - 10 - centerX);
            _expBarRect = new Rectangle(centerX, top + 6, centerW, 14);

            int btnGap = 6;
            int btnW = (centerW - btnGap * 4) / 5;
            int btnY = top + 24;
            int btnH = 40;
            for (int i = 0; i < 5; i++)
                _centerBtnRects[i] = new Rectangle(centerX + i * (btnW + btnGap), btnY, btnW, btnH);
        }

        public override async Task Load()
        {
            await base.Load();
            if (_loadedTheme == UiThemeManager.CurrentId)
                return;
            async Task<Texture2D> L(string p) { try { return await UiThemeManager.LoadThemeTextureAsync(p); } catch { return null; } }
            _texSlot      = await L("Interface/DH/mi_slot.OZP");
            _texIconStats = await L("Interface/DH/mi_menu_allocate.OZP");
            _texIconBag   = await L("Interface/DH/mi_bag.OZP");
            _texIconMap   = await L("Interface/DH/mi_menu_map.OZP");
            _loadedTheme = UiThemeManager.CurrentId;
        }

        public static bool IsAcceptableQuickSlotItem(ItemDefinition def)
        {
            if (def == null) return false;
            if (def.IsQuickSlotConsumable() && !def.IsJewel() && !def.IsUpgradeJewel())
                return true;
            // Also explicitly allow common Group 14 consumables (Apple, HP, MP, Antidote, Alcohol, Town Portal, SD, Complex)
            if (def.Group == 14)
            {
                int id = def.Id;
                if ((id >= 0 && id <= 10) || (id >= 35 && id <= 40))
                    return true;
            }
            return false;
        }

        /// <summary>
        /// Called by InventoryControl when player drops a dragged item onto one of the 3 bottom-left potion squares.
        /// Returns true if accepted so InventoryControl returns the item safely back to bag instead of dropping on ground.
        /// </summary>
        public bool TryAssignDraggedItemAt(InventoryItem item, Point virtualPos)
        {
            if (!Visible || item?.Definition == null)
                return false;

            LayoutBar();
            for (int i = 0; i < 3; i++)
            {
                var dropZone = new Rectangle(_potionRects[i].X - 8, _potionRects[i].Y - 12, _potionRects[i].Width + 16, _potionRects[i].Height + 20);
                if (dropZone.Contains(virtualPos))
                {
                    if (!IsAcceptableQuickSlotItem(item.Definition))
                        return false;

                    _hud?.SetItemAssignmentAt(i, ((byte)item.Definition.Group, item.Definition.Id));
                    SoundController.Instance.PlayBuffer("Sound/iButtonClick.wav");
                    return true;
                }
            }
            return false;
        }

        private bool TryAutoAssignPotionForSlot(int slotIndex)
        {
            if (_hud == null) return false;
            var candidates = _hud.GetConsumableCandidates();
            if (candidates == null || candidates.Count == 0) return false;

            // Preferred item IDs in Group 14 for each slot (largest first):
            // Slot 0 (HP): Large(3), Med(2), Small(1), Apple(0)
            // Slot 1 (MP): Large(6), Med(5), Small(4)
            // Slot 2 (SD): Large SD(37), Med SD(36), Small SD(35), Large Complex(40), Med Complex(39), Small Complex(38), Antidote(8)
            int[] preferred = slotIndex switch
            {
                0 => new[] { 3, 2, 1, 0 },
                1 => new[] { 6, 5, 4 },
                _ => new[] { 37, 36, 35, 40, 39, 38, 8 }
            };

            for (int p = 0; p < preferred.Length; p++)
            {
                for (int c = 0; c < candidates.Count; c++)
                {
                    var cand = candidates[c];
                    if (cand.Group == 14 && cand.Id == preferred[p] && cand.Count > 0)
                    {
                        _hud.SetItemAssignmentAt(slotIndex, (cand.Group, cand.Id));
                        return true;
                    }
                }
            }

            // Fallback: pick first available consumable not already in another slot
            for (int c = 0; c < candidates.Count; c++)
            {
                var cand = candidates[c];
                if (cand.Count > 0)
                {
                    _hud.SetItemAssignmentAt(slotIndex, (cand.Group, cand.Id));
                    return true;
                }
            }
            return false;
        }

        public override bool OnClick()
        {
            base.OnClick();
            return true;
        }

        public override void Update(GameTime gameTime)
        {
            base.Update(gameTime);
            if (!Visible || Status != GameControlStatus.Ready)
                return;

            LayoutBar();
            if (Scene is not GameScene gs)
                return;

            Point tapPoint = Point.Zero;
            bool justPressed = false;
            bool isDown = false;

            var touches = MuGame.Instance.Touch;
            if (touches.Count > 0)
            {
                for (int i = 0; i < touches.Count; i++)
                {
                    var t = touches[i];
                    var vp = UiScaler.ToVirtual(t.Position);
                    var pt = new Point((int)vp.X, (int)vp.Y);

                    // Direct touch-drag release onto one of the 3 potion slots!
                    if (t.State == TouchLocationState.Released)
                    {
                        var dragged = gs.InventoryControl?.GetDraggedItem();
                        if (dragged != null && TryAssignDraggedItemAt(dragged, pt))
                        {
                            gs.InventoryControl.ReturnPickedItemToBag();
                            Scene.SetMouseInputConsumed();
                            _touchWasDown = false;
                            _pressedZone = -1;
                            return;
                        }
                    }

                    if (t.State == TouchLocationState.Pressed || t.State == TouchLocationState.Moved)
                    {
                        if (pt.Y >= Y - 2)
                        {
                            tapPoint = pt;
                            isDown = true;
                            if (t.State == TouchLocationState.Pressed && !_touchWasDown)
                                justPressed = true;
                            break;
                        }
                    }
                }
                _touchWasDown = isDown;
            }
            else
            {
                _touchWasDown = false;
                var mouse = MuGame.Instance.UiMouseState;
                var prev = MuGame.Instance.PrevUiMouseState;
                if (mouse.Position.Y >= Y - 2)
                {
                    isDown = mouse.LeftButton == ButtonState.Pressed;
                    justPressed = isDown && prev.LeftButton == ButtonState.Released;
                    tapPoint = new Point(mouse.Position.X, mouse.Position.Y);
                }
            }

            _pressedZone = -1;
            if (!isDown) return;

            Scene.SetMouseInputConsumed();
            int zone = HitTest(tapPoint);
            _pressedZone = zone;
            if (justPressed && zone >= 0)
                HandleZoneClick(gs, zone);
        }

        private int HitTest(Point p)
        {
            for (int i = 0; i < 3; i++)
                if (_potionRects[i].Contains(p)) return i;
            for (int i = 0; i < 5; i++)
                if (_centerBtnRects[i].Contains(p)) return 10 + i;
            for (int i = 0; i < 3; i++)
                if (_rightIconRects[i].Contains(p)) return 20 + i;
            return -1;
        }

        private void HandleZoneClick(GameScene gs, int zone)
        {
            if (zone >= 0 && zone <= 2)
            {
                // 1. If player picked up a consumable from Inventory, place it directly into this square!
                var dragged = gs.InventoryControl?.GetDraggedItem();
                if (dragged != null && IsAcceptableQuickSlotItem(dragged.Definition))
                {
                    _hud?.SetItemAssignmentAt(zone, ((byte)dragged.Definition.Group, dragged.Definition.Id));
                    gs.InventoryControl.ReturnPickedItemToBag();
                    SoundController.Instance.PlayBuffer("Sound/iButtonClick.wav");
                    return;
                }

                // 2. Otherwise drink the assigned potion (or auto-bind matching potion from bag — NO BÌNH menu!)
                var assigned = _hud?.GetItemAssignmentAt(zone);
                int count = assigned != null ? (_hud?.CountItemInInventory(assigned.Value.Group, assigned.Value.Id) ?? 0) : 0;
                if (assigned != null && count > 0)
                {
                    _hud?.TriggerPotionSlot(zone);
                }
                else if (TryAutoAssignPotionForSlot(zone))
                {
                    _hud?.TriggerPotionSlot(zone);
                }
                return;
            }

            switch (zone)
            {
                case 10: // CHAT
                    if (gs.ChatInput != null)
                    {
                        if (gs.ChatInput.Visible)
                            gs.ChatInput.Hide();
                        else
                        {
                            gs.ChatInput.Show();
                            gs.ChatInput.BringToFront();
                            Scene.FocusControl = gs.ChatInput;
                        }
                    }
                    break;
                case 11: // KỸ NĂNG
                    if (gs.ClassicSkillImprint != null)
                    {
                        gs.ClassicSkillImprint.Toggle();
                        if (gs.ClassicSkillImprint.Visible) gs.ClassicSkillImprint.BringToFront();
                    }
                    break;
                case 12: // MASTER
                    if (gs.ClassicMasteryTree != null)
                    {
                        gs.ClassicMasteryTree.Visible = !gs.ClassicMasteryTree.Visible;
                        if (gs.ClassicMasteryTree.Visible) { gs.ClassicMasteryTree.BringToFront(); Scene.FocusControl = gs.ClassicMasteryTree; }
                    }
                    break;
                case 13: // BANG
                    if (gs.GuildInfo != null)
                    {
                        gs.GuildInfo.Toggle();
                        if (gs.GuildInfo.Visible) { gs.GuildInfo.BringToFront(); Scene.FocusControl = gs.GuildInfo; }
                    }
                    break;
                case 14: // BẠN BÈ
                    gs.FriendList?.Toggle();
                    break;

                case 20: // NV / +ĐIỂM
                    var win = gs.CharacterInfoWindow;
                    if (win != null)
                    {
                        if (win.Visible) win.HideWindow();
                        else { win.ShowWindow(); win.BringToFront(); Scene.FocusControl = win; }
                    }
                    break;
                case 21: // TÚI ĐỒ
                    if (gs.InventoryControl != null)
                    {
                        if (gs.InventoryControl.Visible)
                            gs.InventoryControl.Hide();
                        else
                            gs.InventoryControl.Show();
                    }
                    break;
                case 22: // BẢN ĐỒ (MAP WARP MENU!)
                    var map = gs.MoveCommandWindow;
                    if (map != null)
                    {
                        map.ToggleVisibility();
                        if (map.Visible) { map.BringToFront(); Scene.FocusControl = map; }
                    }
                    break;
            }
        }

        public override void Draw(GameTime gameTime)
        {
            if (!Visible || Status != GameControlStatus.Ready)
                return;

            var sb = GraphicsManager.Instance?.Sprite;
            var pixel = GraphicsManager.Instance?.Pixel;
            var font = GraphicsManager.Instance?.Font;
            if (sb == null || pixel == null)
                return;

            LayoutBar();
            _hud?.EnsureConsumableIconsCached();
            var gs = Scene as GameScene;
            bool holdingConsumable = IsAcceptableQuickSlotItem(gs?.InventoryControl?.GetDraggedItem()?.Definition);

            SpriteBatchScope? scope = null;
            if (!SpriteBatchScope.BatchIsBegun)
            {
                scope = new SpriteBatchScope(sb, SpriteSortMode.Deferred, BlendState.AlphaBlend,
                    SamplerState.LinearClamp, DepthStencilState.None, null, null, UiScaler.SpriteTransform);
            }

            try
            {
                int w = ControlSize.X;
                sb.Draw(pixel, new Rectangle(0, Y, w, BarHeight), new Color(13, 11, 14) * 0.96f);
                sb.Draw(pixel, new Rectangle(0, Y, w, 2), new Color(148, 118, 68));
                sb.Draw(pixel, new Rectangle(0, Y + 2, w, 1), new Color(46, 36, 22));

                // 1. Left: 3 Direct Quick-Drink Potion Slots (HP, MP, SD)
                for (int i = 0; i < 3; i++)
                {
                    var r = _pressedZone == i ? Shrink(_potionRects[i], 2) : _potionRects[i];
                    if (_texSlot != null && !_texSlot.IsDisposed)
                        sb.Draw(_texSlot, r, Color.White);
                    else
                        DrawMetallicBox(sb, pixel, r, new Color(22, 20, 26), new Color(118, 102, 74));

                    // Glowing drop-target frame when holding a potion from Inventory!
                    if (holdingConsumable)
                    {
                        Color glow = new Color(102, 255, 148);
                        sb.Draw(pixel, r, glow * 0.16f);
                        sb.Draw(pixel, new Rectangle(r.X, r.Y, r.Width, 2), glow);
                        sb.Draw(pixel, new Rectangle(r.X, r.Bottom - 2, r.Width, 2), glow);
                        sb.Draw(pixel, new Rectangle(r.X, r.Y, 2, r.Height), glow);
                        sb.Draw(pixel, new Rectangle(r.Right - 2, r.Y, 2, r.Height), glow);
                    }

                    var assigned = _hud?.GetItemAssignmentAt(i);
                    if (assigned != null)
                    {
                        var icon = _hud.GetItemIconByKey(assigned.Value.Group, assigned.Value.Id);
                        int cnt = _hud.CountItemInInventory(assigned.Value.Group, assigned.Value.Id);
                        if (icon != null && !icon.IsDisposed)
                        {
                            var ir = new Rectangle(r.X + 5, r.Y + 5, r.Width - 10, r.Height - 10);
                            sb.Draw(icon, ir, cnt > 0 ? Color.White : new Color(95, 95, 95));
                        }
                        if (font != null)
                            DrawCenteredText(sb, font, cnt.ToString(), new Rectangle(r.X, r.Bottom - 16, r.Width, 14), 0.52f, Color.White);
                    }
                    else if (font != null)
                    {
                        string tag = holdingConsumable ? "THẢ" : (i == 0 ? "HP" : i == 1 ? "MP" : "SD");
                        DrawCenteredText(sb, font, tag, r, 0.56f, holdingConsumable ? new Color(165, 255, 190) : new Color(150, 138, 118));
                    }
                }

                // 2. Red HP Orb + Vertical Gold SD Bar
                uint curHp = _state?.CurrentHealth ?? 0;
                uint maxHp = Math.Max(1u, _state?.MaximumHealth ?? 1);
                DrawOrb(sb, pixel, font, _hpOrbRect, curHp / (float)maxHp,
                    new Color(225, 28, 34), new Color(95, 10, 14), curHp.ToString());

                uint curSd = _state?.CurrentShield ?? 0;
                uint maxSd = Math.Max(1u, _state?.MaximumShield ?? 1);
                DrawVerticalGauge(sb, pixel, _sdBarRect, curSd / (float)maxSd,
                    new Color(242, 198, 52), new Color(148, 106, 18));

                // 3. Center: EXP Bar + 5 Wide Classic Gold Buttons
                ulong exp = _state?.Experience ?? 0;
                ulong nextExp = Math.Max(1UL, _state?.ExperienceForNextLevel ?? 1);
                float expFrac = MathHelper.Clamp((float)(exp / (double)nextExp), 0f, 1f);
                DrawMetallicBox(sb, pixel, _expBarRect, new Color(16, 12, 18), new Color(128, 102, 60));
                int expFillW = Math.Max(0, (int)((_expBarRect.Width - 2) * expFrac));
                if (expFillW > 0)
                {
                    sb.Draw(pixel, new Rectangle(_expBarRect.X + 1, _expBarRect.Y + 1, expFillW, _expBarRect.Height - 2), new Color(195, 58, 155));
                    sb.Draw(pixel, new Rectangle(_expBarRect.X + 1, _expBarRect.Y + 1, expFillW, Math.Max(1, (_expBarRect.Height - 2) / 2)), new Color(245, 115, 210) * 0.7f);
                }
                if (font != null)
                    DrawCenteredText(sb, font, $"EXP {expFrac * 100f:F1}%  ({exp} / {nextExp})", _expBarRect, 0.50f, new Color(205, 235, 255));

                for (int i = 0; i < 5; i++)
                {
                    var br = _pressedZone == 10 + i ? Shrink(_centerBtnRects[i], 2) : _centerBtnRects[i];
                    DrawMetallicBox(sb, pixel, br, new Color(28, 22, 18), new Color(148, 118, 70));
                    sb.Draw(pixel, new Rectangle(br.X + 2, br.Y + 2, br.Width - 4, 2), new Color(96, 72, 40) * 0.65f);
                    if (font != null)
                        DrawCenteredText(sb, font, CenterBtnLabels[i], br, 0.68f, new Color(246, 210, 122));
                }

                // 4. Vertical Purple AG Bar + Blue MP Orb
                uint curAg = _state?.CurrentAbility ?? 0;
                uint maxAg = Math.Max(1u, _state?.MaximumAbility ?? 1);
                DrawVerticalGauge(sb, pixel, _agBarRect, curAg / (float)maxAg,
                    new Color(196, 86, 232), new Color(102, 32, 138));

                uint curMp = _state?.CurrentMana ?? 0;
                uint maxMp = Math.Max(1u, _state?.MaximumMana ?? 1);
                DrawOrb(sb, pixel, font, _mpOrbRect, curMp / (float)maxMp,
                    new Color(38, 118, 242), new Color(12, 34, 96), curMp.ToString());

                // 5. Right: 3 Core Buttons (NV/+ĐIỂM, TÚI ĐỒ, BẢN ĐỒ)
                Texture2D[] icons = { _texIconStats, _texIconBag, _texIconMap };
                int unspentPts = _state?.LevelUpPoints ?? 0;
                for (int i = 0; i < 3; i++)
                {
                    var ir = _pressedZone == 20 + i ? Shrink(_rightIconRects[i], 2) : _rightIconRects[i];
                    bool highlightStats = (i == 0 && unspentPts > 0);
                    bool isMapBtn = (i == 2);
                    DrawMetallicBox(sb, pixel, ir,
                        highlightStats ? new Color(82, 44, 16) : isMapBtn ? new Color(22, 38, 52) : new Color(42, 26, 16),
                        highlightStats ? new Color(255, 212, 92) : isMapBtn ? new Color(110, 196, 238) : new Color(168, 128, 68));

                    var tex = icons[i];
                    if (tex != null && !tex.IsDisposed)
                    {
                        var imgRect = new Rectangle(ir.X + 8, ir.Y + 4, ir.Width - 16, ir.Height - 18);
                        sb.Draw(tex, imgRect, Color.White);
                    }
                    else if (isMapBtn && font != null)
                    {
                        DrawCenteredText(sb, font, "MAP", new Rectangle(ir.X, ir.Y + 6, ir.Width, ir.Height - 22), 0.64f, new Color(138, 224, 255));
                    }
                    if (font != null)
                    {
                        string lbl = highlightStats ? "+ĐIỂM" : RightIconLabels[i];
                        DrawCenteredText(sb, font, lbl, new Rectangle(ir.X, ir.Bottom - 16, ir.Width, 14), 0.50f,
                            highlightStats ? new Color(160, 255, 168) : isMapBtn ? new Color(168, 232, 255) : new Color(248, 216, 140));
                    }

                    // Crisp unspent point badge pill on top of NV/+ĐIỂM button
                    if (highlightStats && font != null)
                    {
                        string badge = unspentPts > 999 ? "+999" : $"+{unspentPts}";
                        var bRect = new Rectangle(ir.X + 2, ir.Y - 11, ir.Width - 4, 15);
                        DrawMetallicBox(sb, pixel, bRect, new Color(188, 62, 18), new Color(255, 224, 118));
                        DrawCenteredText(sb, font, badge, bRect, 0.48f, Color.White);
                    }
                }
            }
            finally
            {
                scope?.Dispose();
            }
        }

        private static void DrawMetallicBox(SpriteBatch sb, Texture2D pixel, Rectangle r, Color bg, Color border)
        {
            sb.Draw(pixel, r, bg);
            sb.Draw(pixel, new Rectangle(r.X, r.Y, r.Width, 1), border);
            sb.Draw(pixel, new Rectangle(r.X, r.Bottom - 1, r.Width, 1), border * 0.65f);
            sb.Draw(pixel, new Rectangle(r.X, r.Y, 1, r.Height), border * 0.85f);
            sb.Draw(pixel, new Rectangle(r.Right - 1, r.Y, 1, r.Height), border * 0.85f);
        }

        private static void DrawVerticalGauge(SpriteBatch sb, Texture2D pixel, Rectangle r, float frac, Color bright, Color dark)
        {
            frac = MathHelper.Clamp(frac, 0f, 1f);
            DrawMetallicBox(sb, pixel, r, new Color(18, 16, 22), new Color(140, 118, 76));
            int innerH = r.Height - 2;
            int fillH = Math.Max(0, (int)(innerH * frac));
            if (fillH > 0)
            {
                int fy = r.Bottom - 1 - fillH;
                sb.Draw(pixel, new Rectangle(r.X + 1, fy, r.Width - 2, fillH), dark);
                sb.Draw(pixel, new Rectangle(r.X + 2, fy, Math.Max(1, (r.Width - 4) / 2), fillH), bright);
            }
        }

        private static void DrawOrb(SpriteBatch sb, Texture2D pixel, SpriteFont font, Rectangle r, float frac, Color bright, Color dark, string valueText)
        {
            frac = MathHelper.Clamp(frac, 0f, 1f);
            int cx = r.X + r.Width / 2;
            int cy = r.Y + r.Height / 2;
            int rad = Math.Min(r.Width, r.Height) / 2;
            int fillCutY = r.Bottom - (int)(r.Height * frac);

            for (int dy = -rad; dy <= rad; dy++)
            {
                int span = (int)MathF.Sqrt(Math.Max(0f, rad * rad - dy * dy));
                int y = cy + dy;
                sb.Draw(pixel, new Rectangle(cx - span, y, span * 2, 1), new Color(156, 128, 76));
                int innerSpan = Math.Max(0, span - 2);
                if (innerSpan > 0)
                {
                    bool filled = y >= fillCutY;
                    Color rowColor = filled
                        ? Color.Lerp(bright, dark, MathHelper.Clamp((dy + rad) / (float)(rad * 2), 0f, 1f))
                        : new Color(24, 22, 26);
                    sb.Draw(pixel, new Rectangle(cx - innerSpan, y, innerSpan * 2, 1), rowColor);
                }
            }
            sb.Draw(pixel, new Rectangle(cx - rad / 2, cy - rad / 2, rad / 2, 4), Color.White * 0.25f);

            if (font != null && !string.IsNullOrEmpty(valueText))
                DrawCenteredText(sb, font, valueText, r, 0.62f, Color.White);
        }

        private static void DrawCenteredText(SpriteBatch sb, SpriteFont font, string text, Rectangle r, float maxScale, Color color)
        {
            var sz = font.MeasureString(text);
            float sc = MathF.Min(maxScale, (r.Width - 6f) / MathF.Max(1f, sz.X));
            var pos = new Vector2(r.X + (r.Width - sz.X * sc) / 2f, r.Y + (r.Height - sz.Y * sc) / 2f);
            sb.DrawString(font, text, pos + Vector2.One, Color.Black * 0.92f, 0f, Vector2.Zero, sc, SpriteEffects.None, 0f);
            sb.DrawString(font, text, pos, color, 0f, Vector2.Zero, sc, SpriteEffects.None, 0f);
        }

        private static Rectangle Shrink(Rectangle r, int amount)
            => new Rectangle(r.X + amount, r.Y + amount, Math.Max(1, r.Width - amount * 2), Math.Max(1, r.Height - amount * 2));
    }
}
'''

with open("Client.Main/Controls/UI/Game/Hud/Classic/BottomBarControl.cs", "w", encoding="utf-8") as f:
    f.write(bottom_bar_cs)

# ------------------------------------------------------------------
# 9c-ter. CharacterInfoWindowControl: Fix Classic/Season6 Stat Allocation Misalignment!
#         Fixes BuildOrnate clobbering ControlSize/ViewSize + replaces stretched static surface
#         with a crisp, centered 456x540 Mobile Classic Stat Panel (+1/+5/+10/+25 quick add).
# ------------------------------------------------------------------
mobile_char_cs = r'''using System;
using System.Threading.Tasks;
using Client.Main.Controllers;
using Client.Main.Controls.UI.Common;
using Client.Main.Controls.UI.Game.Common;
using Client.Main.Core.Client;
using Client.Main.Core.Utilities;
using Client.Main.Graphics;
using Client.Main.Models;
using Client.Main.Networking;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using Microsoft.Xna.Framework.Input;
using Microsoft.Xna.Framework.Input.Touch;
using MUnique.OpenMU.Network.Packets;

namespace Client.Main.Controls.UI.Game.Character
{
    public partial class CharacterInfoWindowControl
    {
        private const int MobilePanelW = 456;
        private const int MobilePanelH = 540;
        private static readonly int[] MobileAddSteps = { 1, 5, 10, 25 };
        private static readonly string[] MobileStatTags = { "STR", "AGI", "VIT", "ENE", "CMD" };
        private static readonly string[] MobileStatSubtitles = { "Sức mạnh", "Nhanh nhẹn", "Thể lực", "Năng lượng", "Mệnh lệnh" };

        private int _mobileAddStep = 1;
        private bool _mobileTouchWasDown;
        private int _mobilePressedTarget = -1; // 0 = close, 10..13 = steps, 20..24 = stat plus buttons
        private bool _mobileAddingPoints;

        private Rectangle _mobileCloseRect;
        private readonly Rectangle[] _mobileStepRects = new Rectangle[4];
        private readonly Rectangle[] _mobileStatCardRects = new Rectangle[BTN_STAT_COUNT];
        private readonly Rectangle[] _mobileStatPlusRects = new Rectangle[BTN_STAT_COUNT];

        private void CenterMobileClassicWindow()
        {
            Scale = 1f;
            Align = ControlAlign.None;
            ControlSize = new Point(MobilePanelW, MobilePanelH);
            ViewSize = ControlSize;

            int vw = Math.Max(MobilePanelW + 16, UiScaler.VirtualSize.X);
            int vh = Math.Max(MobilePanelH + 116, UiScaler.VirtualSize.Y);
            X = (vw - MobilePanelW) / 2;

            int availTop = 44;
            int availBottom = vh - 76;
            int centeredY = availTop + (availBottom - availTop - MobilePanelH) / 2;
            Y = Math.Clamp(centeredY, availTop, Math.Max(availTop, availBottom - MobilePanelH));
        }

        private void ComputeMobileClassicLayout(int statCount)
        {
            int ox = DisplayRectangle.X;
            int oy = DisplayRectangle.Y;

            _mobileCloseRect = new Rectangle(ox + MobilePanelW - 44, oy + 6, 36, 30);

            // Step selector pills inside row y=116..150
            int stepW = 58;
            int stepH = 26;
            int stepGap = 6;
            int stepTotalW = 4 * stepW + 3 * stepGap;
            int stepStartX = ox + MobilePanelW - 14 - 8 - stepTotalW;
            int stepY = oy + 120;
            for (int i = 0; i < 4; i++)
                _mobileStepRects[i] = new Rectangle(stepStartX + i * (stepW + stepGap), stepY, stepW, stepH);

            // Stat rows inside y=156..474
            int cardH = statCount >= 5 ? 58 : 72;
            int cardGap = statCount >= 5 ? 6 : 8;
            int btnW = 68;
            int btnH = cardH - 18;

            for (int i = 0; i < BTN_STAT_COUNT; i++)
            {
                if (i >= statCount)
                {
                    _mobileStatCardRects[i] = Rectangle.Empty;
                    _mobileStatPlusRects[i] = Rectangle.Empty;
                    continue;
                }

                int cy = oy + 156 + i * (cardH + cardGap);
                var card = new Rectangle(ox + 14, cy, MobilePanelW - 28, cardH);
                _mobileStatCardRects[i] = card;
                _mobileStatPlusRects[i] = new Rectangle(card.Right - btnW - 8, card.Y + (card.Height - btnH) / 2, btnW, btnH);
            }
        }

        private void HandleMobileClassicInput()
        {
            if (Scale != 1f || ControlSize.X != MobilePanelW || ControlSize.Y != MobilePanelH)
                CenterMobileClassicWindow();

            int statCount = (_hasCachedSnapshot && _cachedSnapshot.IsDarkLordFamily) ? 5 : 4;
            ComputeMobileClassicLayout(statCount);

            var panelRect = new Rectangle(DisplayRectangle.X, DisplayRectangle.Y, MobilePanelW, MobilePanelH);
            Point pt = Point.Zero;
            bool isDown = false;
            bool justPressed = false;

            var touches = MuGame.Instance.Touch;
            if (touches.Count > 0)
            {
                for (int i = 0; i < touches.Count; i++)
                {
                    var t = touches[i];
                    if (t.State == TouchLocationState.Pressed || t.State == TouchLocationState.Moved)
                    {
                        var vp = UiScaler.ToVirtual(t.Position);
                        var p = new Point((int)vp.X, (int)vp.Y);
                        if (panelRect.Contains(p))
                        {
                            pt = p;
                            isDown = true;
                            if (t.State == TouchLocationState.Pressed && !_mobileTouchWasDown)
                                justPressed = true;
                            break;
                        }
                    }
                }
                _mobileTouchWasDown = isDown;
            }
            else
            {
                _mobileTouchWasDown = false;
                var mouse = MuGame.Instance.UiMouseState;
                var prev = MuGame.Instance.PrevUiMouseState;
                var p = mouse.Position;
                if (panelRect.Contains(p))
                {
                    isDown = mouse.LeftButton == ButtonState.Pressed;
                    justPressed = isDown && prev.LeftButton == ButtonState.Released;
                    pt = p;
                }
            }

            _mobilePressedTarget = -1;
            if (!isDown)
                return;

            Scene?.SetMouseInputConsumed();

            int hit = -1;
            if (_mobileCloseRect.Contains(pt))
            {
                hit = 0;
            }
            else
            {
                for (int i = 0; i < 4; i++)
                {
                    if (_mobileStepRects[i].Contains(pt)) { hit = 10 + i; break; }
                }
                if (hit < 0)
                {
                    for (int i = 0; i < statCount; i++)
                    {
                        if (_mobileStatPlusRects[i].Contains(pt)) { hit = 20 + i; break; }
                    }
                }
            }

            _mobilePressedTarget = hit;
            if (!justPressed || hit < 0)
                return;

            if (hit == 0)
            {
                SoundController.Instance.PlayBuffer("Sound/iButtonClick.wav");
                HideWindow();
            }
            else if (hit >= 10 && hit < 14)
            {
                _mobileAddStep = MobileAddSteps[hit - 10];
                SoundController.Instance.PlayBuffer("Sound/iButtonClick.wav");
            }
            else if (hit >= 20 && hit < 20 + statCount)
            {
                OnMobileStatAddClicked(hit - 20);
            }
        }

        private void OnMobileStatAddClicked(int statIndex)
        {
            if (_mobileAddingPoints)
                return;

            if ((uint)statIndex >= BTN_STAT_COUNT || _characterState == null || _characterState.LevelUpPoints == 0)
                return;

            if (_networkManager == null || !_networkManager.IsConnected || _networkManager.CurrentState < ClientConnectionState.InGame)
            {
                MessageWindow.Show("Không thể cộng điểm: mất kết nối máy chủ.");
                return;
            }

            CharacterStatAttribute attributeToSend = statIndex switch
            {
                0 => CharacterStatAttribute.Strength,
                1 => CharacterStatAttribute.Agility,
                2 => CharacterStatAttribute.Vitality,
                3 => CharacterStatAttribute.Energy,
                4 => CharacterStatAttribute.Leadership,
                _ => CharacterStatAttribute.Strength
            };

            if (attributeToSend == CharacterStatAttribute.Leadership &&
                !(_characterState.Class == CharacterClassNumber.DarkLord || _characterState.Class == CharacterClassNumber.LordEmperor))
            {
                return;
            }

            var service = _networkManager.GetCharacterService();
            if (service == null)
                return;

            int count = Math.Min(_mobileAddStep, _characterState.LevelUpPoints);
            if (count <= 0)
                return;

            SoundController.Instance.PlayBuffer("Sound/iButtonClick.wav");

            if (count == 1)
            {
                _ = service.SendIncreaseCharacterStatPointRequestAsync(attributeToSend);
                return;
            }

            _mobileAddingPoints = true;
            _ = Task.Run(async () =>
            {
                try
                {
                    for (int n = 0; n < count; n++)
                    {
                        if (_characterState == null || _characterState.LevelUpPoints == 0 || _networkManager == null || !_networkManager.IsConnected)
                            break;
                        await service.SendIncreaseCharacterStatPointRequestAsync(attributeToSend);
                        if (n + 1 < count)
                            await Task.Delay(35);
                    }
                }
                catch
                {
                    // Ignore transient disconnect errors during batch add
                }
                finally
                {
                    _mobileAddingPoints = false;
                }
            });
        }

        private void DrawMobileClassic(SpriteBatch sb, SpriteFont font)
        {
            var pixel = GraphicsManager.Instance?.Pixel;
            if (pixel == null || font == null)
                return;

            if (Scale != 1f || ControlSize.X != MobilePanelW || ControlSize.Y != MobilePanelH)
                CenterMobileClassicWindow();

            if (!_hasCachedSnapshot)
                UpdateDisplayData();

            var snap = _cachedSnapshot;
            int statCount = snap.IsDarkLordFamily ? 5 : 4;
            ComputeMobileClassicLayout(statCount);

            int ox = DisplayRectangle.X;
            int oy = DisplayRectangle.Y;
            float a = Alpha;

            // Outer dark metallic panel frame with double bronze/gold border
            var panelRect = new Rectangle(ox, oy, MobilePanelW, MobilePanelH);
            sb.Draw(pixel, new Rectangle(ox - 2, oy - 2, MobilePanelW + 4, MobilePanelH + 4), Color.Black * (0.55f * a));
            DrawMobileBox(sb, pixel, panelRect, new Color(16, 14, 20) * (0.97f * a), new Color(172, 134, 72) * a);
            DrawMobileBox(sb, pixel, new Rectangle(ox + 2, oy + 2, MobilePanelW - 4, MobilePanelH - 4), Color.Transparent, new Color(68, 52, 30) * (0.85f * a));

            // 1. Title Bar (0..42)
            var titleRect = new Rectangle(ox + 2, oy + 2, MobilePanelW - 4, 40);
            sb.Draw(pixel, titleRect, new Color(34, 24, 18) * (0.98f * a));
            sb.Draw(pixel, new Rectangle(titleRect.X, titleRect.Y, titleRect.Width, 2), new Color(224, 178, 86) * a);
            sb.Draw(pixel, new Rectangle(titleRect.X, titleRect.Bottom - 1, titleRect.Width, 1), new Color(152, 118, 62) * a);

            string titleName = CleanMobileAscii(string.IsNullOrEmpty(snap.Name) ? "Hero" : snap.Name);
            string titleClass = CleanMobileAscii(CharacterClassDatabase.GetClassName(snap.Class));
            string fullTitle = $"{titleName}  ({titleClass})";
            DrawMobileTextLeft(sb, font, fullTitle, new Rectangle(ox + 16, oy + 4, MobilePanelW - 72, 36), 0.74f, new Color(255, 224, 138) * a);

            // Close X Button
            var closeR = _mobilePressedTarget == 0 ? ShrinkMobileRect(_mobileCloseRect, 1) : _mobileCloseRect;
            DrawMobileBox(sb, pixel, closeR, new Color(138, 34, 34) * a, new Color(236, 152, 128) * a);
            DrawMobileTextCenter(sb, font, "X", closeR, 0.72f, Color.White * a);

            // 2. Summary Header Card (48..110)
            var sumRect = new Rectangle(ox + 14, oy + 48, MobilePanelW - 28, 62);
            DrawMobileBox(sb, pixel, sumRect, new Color(24, 21, 30) * a, new Color(108, 88, 54) * a);

            string lvText = snap.MasterLevel > 0
                ? $"Lv.{snap.Level}   Master.{snap.MasterLevel}"
                : $"Lv.{snap.Level}";
            if (snap.Resets is ushort rsVal)
                lvText += $"   RS.{rsVal}";
            DrawMobileTextLeft(sb, font, lvText, new Rectangle(sumRect.X + 12, sumRect.Y + 6, 240, 24), 0.68f, new Color(245, 238, 220) * a);

            // Points pill on top-right of summary card
            int pts = snap.LevelUpPoints;
            var ptsRect = new Rectangle(sumRect.Right - 166, sumRect.Y + 6, 156, 24);
            DrawMobileBox(sb, pixel, ptsRect,
                (pts > 0 ? new Color(156, 68, 18) : new Color(34, 32, 40)) * a,
                (pts > 0 ? new Color(255, 206, 96) : new Color(92, 86, 78)) * a);
            DrawMobileTextCenter(sb, font, pts > 0 ? $"Điểm còn: +{pts}" : "Điểm còn: 0", ptsRect, 0.60f,
                (pts > 0 ? new Color(190, 255, 185) : new Color(170, 165, 158)) * a);

            // EXP Progress Bar
            ulong prevExp = snap.Level > 1 ? (ulong)((snap.Level - 1 + 9) * (snap.Level - 1) * (snap.Level - 1) * 10) : 0;
            ulong curInLv = snap.Experience >= prevExp ? snap.Experience - prevExp : 0;
            ulong needInLv = snap.ExperienceForNextLevel > prevExp ? snap.ExperienceForNextLevel - prevExp : snap.ExperienceForNextLevel;
            float expPct = needInLv > 0 ? MathHelper.Clamp((float)(curInLv / (double)needInLv), 0f, 1f) : 0f;

            var expRect = new Rectangle(sumRect.X + 12, sumRect.Y + 38, sumRect.Width - 24, 15);
            DrawMobileBox(sb, pixel, expRect, new Color(12, 10, 16) * a, new Color(118, 94, 56) * a);
            int expFill = Math.Max(0, (int)((expRect.Width - 2) * expPct));
            if (expFill > 0)
            {
                sb.Draw(pixel, new Rectangle(expRect.X + 1, expRect.Y + 1, expFill, expRect.Height - 2), new Color(188, 62, 154) * a);
                sb.Draw(pixel, new Rectangle(expRect.X + 1, expRect.Y + 1, expFill, 5), new Color(242, 128, 212) * (0.7f * a));
            }
            DrawMobileTextCenter(sb, font, $"EXP: {expPct * 100f:F1}%", expRect, 0.50f, Color.White * a);

            // 3. Quick-Add Step Selector Bar (116..150)
            var stepBar = new Rectangle(ox + 14, oy + 116, MobilePanelW - 28, 34);
            DrawMobileBox(sb, pixel, stepBar, new Color(22, 20, 28) * a, new Color(88, 74, 48) * a);
            DrawMobileTextLeft(sb, font, "Mỗi lần cộng:", new Rectangle(stepBar.X + 12, stepBar.Y, 150, stepBar.Height), 0.58f, new Color(214, 198, 164) * a);

            for (int i = 0; i < 4; i++)
            {
                bool active = _mobileAddStep == MobileAddSteps[i];
                var sr = _mobilePressedTarget == 10 + i ? ShrinkMobileRect(_mobileStepRects[i], 1) : _mobileStepRects[i];
                DrawMobileBox(sb, pixel, sr,
                    (active ? new Color(152, 86, 22) : new Color(34, 32, 42)) * a,
                    (active ? new Color(255, 214, 102) : new Color(96, 86, 70)) * a);
                DrawMobileTextCenter(sb, font, $"+{MobileAddSteps[i]}", sr, 0.60f,
                    (active ? Color.White : new Color(205, 196, 178)) * a);
            }

            // 4. Stat Cards (STR / AGI / VIT / ENE [/ CMD])
            for (int i = 0; i < statCount; i++)
            {
                var card = _mobileStatCardRects[i];
                var plusR = _mobileStatPlusRects[i];
                if (card.Width <= 0) continue;

                DrawMobileBox(sb, pixel, card, new Color(24, 22, 30) * a, new Color(102, 84, 54) * a);
                sb.Draw(pixel, new Rectangle(card.X + 1, card.Y + 1, 4, card.Height - 2), new Color(212, 162, 68) * (0.9f * a));

                int leftContentW = plusR.X - card.X - 18;
                int topRowH = card.Height >= 66 ? 30 : 26;

                // Tag + Subtitle
                DrawMobileTextLeft(sb, font, MobileStatTags[i], new Rectangle(card.X + 14, card.Y + 4, 54, topRowH), 0.74f, new Color(255, 212, 108) * a);
                DrawMobileTextLeft(sb, font, MobileStatSubtitles[i], new Rectangle(card.X + 70, card.Y + 5, 118, topRowH), 0.54f, new Color(172, 164, 148) * a);

                // Base + Added stat value right-aligned cleanly before '+' button
                ushort baseVal = snap.GetBaseStat(i);
                ushort addVal = snap.GetAddedStat(i);
                string valText = addVal > 0 ? $"{baseVal} (+{addVal})" : baseVal.ToString();
                Color valColor = addVal > 0 ? new Color(130, 232, 155) : Color.White;
                DrawMobileTextRight(sb, font, valText, new Rectangle(card.X + 185, card.Y + 4, plusR.X - (card.X + 185) - 10, topRowH), 0.72f, valColor * a);

                // Divider line inside card
                int divY = card.Y + topRowH + 2;
                sb.Draw(pixel, new Rectangle(card.X + 12, divY, leftContentW, 1), new Color(76, 64, 44) * (0.65f * a));

                // Detail line cleanly below divider
                string detail = i switch
                {
                    0 => snap.HasPhysicalDamage
                        ? $"Sát thương: {snap.PhysicalMin}~{snap.PhysicalMax}   |   Tốc độ: +{snap.AttackSpeed}"
                        : $"Tổng sức mạnh: {baseVal + addVal}",
                    1 => $"Phòng thủ: +{snap.Defense}   |   PvP: {snap.PvPAttackRate}% / {snap.PvPDefenseRate}%",
                    2 => $"Máu (HP): {snap.CurrentHealth}/{snap.MaxHealth}   |   SD: {snap.CurrentShield}/{snap.MaxShield}",
                    3 => snap.HasMagicalDamage
                        ? $"Phép: {snap.MagicalMin}~{snap.MagicalMax}   |   MP: {snap.CurrentMana}/{snap.MaxMana}"
                        : $"Mana (MP): {snap.CurrentMana}/{snap.MaxMana}   |   AG: {snap.CurrentAbility}/{snap.MaxAbility}",
                    _ => $"Mệnh lệnh (CMD): {baseVal + addVal}"
                };
                DrawMobileTextLeft(sb, font, detail, new Rectangle(card.X + 14, divY + 4, leftContentW, card.Bottom - divY - 6), 0.54f, new Color(196, 206, 222) * a);

                // Big Thumb-Friendly '+' Button on Right
                bool canAdd = pts > 0 && !_mobileAddingPoints;
                var drawPlus = (_mobilePressedTarget == 20 + i && canAdd) ? ShrinkMobileRect(plusR, 2) : plusR;
                DrawMobileBox(sb, pixel, drawPlus,
                    (canAdd ? new Color(168, 78, 20) : new Color(34, 32, 38)) * a,
                    (canAdd ? new Color(255, 212, 98) : new Color(76, 72, 68)) * a);
                if (canAdd)
                    sb.Draw(pixel, new Rectangle(drawPlus.X + 2, drawPlus.Y + 2, drawPlus.Width - 4, 2), new Color(255, 230, 150) * (0.55f * a));
                DrawMobileTextCenter(sb, font, $"+{_mobileAddStep}", drawPlus, 0.74f,
                    (canAdd ? Color.White : new Color(115, 112, 110)) * a);
            }

            // 5. Combat Footer Strip (482..526)
            var footRect = new Rectangle(ox + 14, oy + 482, MobilePanelW - 28, 44);
            DrawMobileBox(sb, pixel, footRect, new Color(22, 19, 26) * a, new Color(114, 92, 56) * a);
            string combatLine = $"Công PvM: {snap.PvMAttackRate}%    |    Thủ PvM: {snap.PvMDefenseRate}%    |    Phòng thủ: +{snap.Defense}";
            DrawMobileTextCenter(sb, font, combatLine, footRect, 0.58f, new Color(246, 206, 120) * a);
        }

        private static void DrawMobileBox(SpriteBatch sb, Texture2D pixel, Rectangle r, Color bg, Color border)
        {
            if (bg.A > 0)
                sb.Draw(pixel, r, bg);
            sb.Draw(pixel, new Rectangle(r.X, r.Y, r.Width, 1), border);
            sb.Draw(pixel, new Rectangle(r.X, r.Bottom - 1, r.Width, 1), border * 0.7f);
            sb.Draw(pixel, new Rectangle(r.X, r.Y, 1, r.Height), border * 0.85f);
            sb.Draw(pixel, new Rectangle(r.Right - 1, r.Y, 1, r.Height), border * 0.85f);
        }

        private static void DrawMobileTextLeft(SpriteBatch sb, SpriteFont font, string text, Rectangle r, float maxScale, Color color)
        {
            if (string.IsNullOrEmpty(text)) return;
            var sz = font.MeasureString(text);
            float sc = MathF.Min(maxScale, (r.Width - 4f) / MathF.Max(1f, sz.X));
            float y = r.Y + (r.Height - sz.Y * sc) / 2f;
            sb.DrawString(font, text, new Vector2(r.X + 1f, y + 1f), Color.Black * 0.85f, 0f, Vector2.Zero, sc, SpriteEffects.None, 0f);
            sb.DrawString(font, text, new Vector2(r.X, y), color, 0f, Vector2.Zero, sc, SpriteEffects.None, 0f);
        }

        private static void DrawMobileTextRight(SpriteBatch sb, SpriteFont font, string text, Rectangle r, float maxScale, Color color)
        {
            if (string.IsNullOrEmpty(text)) return;
            var sz = font.MeasureString(text);
            float sc = MathF.Min(maxScale, (r.Width - 4f) / MathF.Max(1f, sz.X));
            float x = r.Right - sz.X * sc;
            float y = r.Y + (r.Height - sz.Y * sc) / 2f;
            sb.DrawString(font, text, new Vector2(x + 1f, y + 1f), Color.Black * 0.85f, 0f, Vector2.Zero, sc, SpriteEffects.None, 0f);
            sb.DrawString(font, text, new Vector2(x, y), color, 0f, Vector2.Zero, sc, SpriteEffects.None, 0f);
        }

        private static void DrawMobileTextCenter(SpriteBatch sb, SpriteFont font, string text, Rectangle r, float maxScale, Color color)
        {
            if (string.IsNullOrEmpty(text)) return;
            var sz = font.MeasureString(text);
            float sc = MathF.Min(maxScale, (r.Width - 8f) / MathF.Max(1f, sz.X));
            float x = r.X + (r.Width - sz.X * sc) / 2f;
            float y = r.Y + (r.Height - sz.Y * sc) / 2f;
            sb.DrawString(font, text, new Vector2(x + 1f, y + 1f), Color.Black * 0.85f, 0f, Vector2.Zero, sc, SpriteEffects.None, 0f);
            sb.DrawString(font, text, new Vector2(x, y), color, 0f, Vector2.Zero, sc, SpriteEffects.None, 0f);
        }

        private static Rectangle ShrinkMobileRect(Rectangle r, int amount)
            => new Rectangle(r.X + amount, r.Y + amount, Math.Max(1, r.Width - amount * 2), Math.Max(1, r.Height - amount * 2));

        private static string CleanMobileAscii(string input)
        {
            if (string.IsNullOrEmpty(input)) return string.Empty;
            var sb = new System.Text.StringBuilder(input.Length);
            for (int i = 0; i < input.Length; i++)
            {
                char c = input[i];
                if ((c >= 32 && c <= 126) || (c >= 0x00A0 && c <= 0x017F) || (c >= 0x01A0 && c <= 0x01B0) || (c >= 0x1EA0 && c <= 0x1EF9)) sb.Append(c);
            }
            return sb.ToString();
        }
    }
}
'''

with open("Client.Main/Controls/UI/Game/Character/CharacterInfoWindowControl.MobileClassic.cs", "w", encoding="utf-8") as f:
    f.write(mobile_char_cs)

with open("Client.Main/Controls/UI/Game/Character/CharacterInfoWindowControl.cs", "r", encoding="utf-8") as f:
    src = f.read()

old_ci_load = """            if (IsSeason6)
            {
                await EnsureSeason6AssetsAsync();
                _font = GraphicsManager.Instance.Font;
                InitializeLayout();
                InvalidateStaticSurface();
                UpdateDisplayData();
                _loadedTheme = UiThemeManager.CurrentId;
                return;
            }"""
new_ci_load = """            if (IsSeason6)
            {
                await EnsureSeason6AssetsAsync();
                _font = GraphicsManager.Instance.Font;
                InitializeLayout();
                CenterMobileClassicWindow();
                InvalidateStaticSurface();
                UpdateDisplayData();
                _loadedTheme = UiThemeManager.CurrentId;
                return;
            }"""
assert old_ci_load in src, "CharacterInfoWindowControl Load IsSeason6 block not found"
src = src.replace(old_ci_load, new_ci_load, 1)

old_ci_input = """        private void HandleButtonInput()
        {
            if (!IsSeason6)
            {
                HandleOrnateInput();
                return;
            }"""
new_ci_input = """        private void HandleButtonInput()
        {
            if (!IsSeason6)
            {
                HandleOrnateInput();
                return;
            }

            HandleMobileClassicInput();
            return;"""
assert old_ci_input in src, "CharacterInfoWindowControl HandleButtonInput not found"
src = src.replace(old_ci_input, new_ci_input, 1)

old_ci_draw = """            if (IsSeason6)
                EnsureStaticSurface();

            var spriteBatch = GraphicsManager.Instance.Sprite;
            SpriteBatchScope? scope = null;
            if (!SpriteBatchScope.BatchIsBegun)
            {
                scope = new SpriteBatchScope(spriteBatch, SpriteSortMode.Deferred, BlendState.AlphaBlend, SamplerState.LinearClamp, transform: UiScaler.SpriteTransform);
            }

            try
            {
                if (!IsSeason6)
                {
                    using (UiScaler.PushLocalScale(DisplayRectangle.Location.ToVector2(), Scale))
                    using (new SpriteBatchScope(spriteBatch, SpriteSortMode.Deferred, BlendState.AlphaBlend, SamplerState.LinearClamp,
                               transform: UiScaler.SpriteTransform))
                    {
                        DrawOrnate(spriteBatch);
                    }
                    return;
                }

                if (_staticSurface != null && !_staticSurface.IsDisposed)
                {
                    spriteBatch.Draw(_staticSurface, DisplayRectangle, Color.White * Alpha);
                }

                DrawTexts(spriteBatch, font);
                DrawButtons(spriteBatch);
                DrawHeaderCloseButton(spriteBatch);
            }"""
new_ci_draw = """            var spriteBatch = GraphicsManager.Instance.Sprite;
            SpriteBatchScope? scope = null;
            if (!SpriteBatchScope.BatchIsBegun)
            {
                scope = new SpriteBatchScope(spriteBatch, SpriteSortMode.Deferred, BlendState.AlphaBlend, SamplerState.LinearClamp, transform: UiScaler.SpriteTransform);
            }

            try
            {
                if (!IsSeason6)
                {
                    using (UiScaler.PushLocalScale(DisplayRectangle.Location.ToVector2(), Scale))
                    using (new SpriteBatchScope(spriteBatch, SpriteSortMode.Deferred, BlendState.AlphaBlend, SamplerState.LinearClamp,
                               transform: UiScaler.SpriteTransform))
                    {
                        DrawOrnate(spriteBatch);
                    }
                    return;
                }

                DrawMobileClassic(spriteBatch, font);
            }"""
assert old_ci_draw in src, "CharacterInfoWindowControl Draw block not found"
src = src.replace(old_ci_draw, new_ci_draw, 1)

# CRITICAL FIX: Never let BuildOrnate overwrite ControlSize/ViewSize when IsSeason6 (Classic) is active!
old_ci_ornate_call = "            BuildOrnate(snapshot);"
new_ci_ornate_call = "            if (!IsSeason6)\n                BuildOrnate(snapshot);"
assert old_ci_ornate_call in src, "CharacterInfoWindowControl BuildOrnate call not found"
src = src.replace(old_ci_ornate_call, new_ci_ornate_call, 1)

old_ci_show = """        public void ShowWindow()
        {
            if (!IsSeason6 && !_ornateMoved && Y < OrnateMinTop)
                Y = OrnateMinTop;"""
new_ci_show = """        public void ShowWindow()
        {
            if (IsSeason6)
                CenterMobileClassicWindow();
            else if (!_ornateMoved && Y < OrnateMinTop)
                Y = OrnateMinTop;"""
assert old_ci_show in src, "CharacterInfoWindowControl ShowWindow not found"
src = src.replace(old_ci_show, new_ci_show, 1)

old_ci_resize = """        protected override void OnScreenSizeChanged()
        {
            base.OnScreenSizeChanged();
            InvalidateStaticSurface();
        }"""
new_ci_resize = """        protected override void OnScreenSizeChanged()
        {
            base.OnScreenSizeChanged();
            if (IsSeason6)
                CenterMobileClassicWindow();
            InvalidateStaticSurface();
        }"""
assert old_ci_resize in src, "CharacterInfoWindowControl OnScreenSizeChanged not found"
src = src.replace(old_ci_resize, new_ci_resize, 1)

with open("Client.Main/Controls/UI/Game/Character/CharacterInfoWindowControl.cs", "w", encoding="utf-8") as f:
    f.write(src)

# ------------------------------------------------------------------
# 9d. InventoryLayout.cs: Fix static init order bug (GridX was 198 instead of 62!) + full 8x8 = 64 slots!
# ------------------------------------------------------------------
with open("Client.Main/Controls/UI/Game/Hud/Classic/InventoryLayout.cs", "r", encoding="utf-8") as f:
    src = f.read()

src = src.replace("public static int PanelH { get; set; } = 716;", "public static int PanelH { get; set; } = 746;", 1)

old_inv_grid = """    public static int GridX { get; set; } = (PanelW - GridCols * GridCellSize) / 2;
    public static int GridY { get; set; } = 408;
    public static int GridFrameX { get; set; } = 16;
    public static int GridFrameY { get; set; } = 404;
    public static int GridFrameW { get; set; } = 364;
    public static int GridFrameH { get; set; } = 292;
    public static int GridCellSize { get; set; } = 34;
    public static int GridCols { get; set; } = 8;
    public static int GridRows { get; set; } = 7;

    public static int MoneyY { get; set; } = 659;
    public static int FooterY { get; set; } = 646;"""

new_inv_grid = """    public static int GridCellSize { get; set; } = 34;
    public static int GridCols { get; set; } = 8;
    public static int GridRows { get; set; } = 8;
    public static int GridX { get; set; } = (PanelW - GridCols * GridCellSize) / 2;
    public static int GridY { get; set; } = 408;
    public static int GridFrameX { get; set; } = 16;
    public static int GridFrameY { get; set; } = 404;
    public static int GridFrameW { get; set; } = 364;
    public static int GridFrameH { get; set; } = 280;

    public static int MoneyY { get; set; } = 698;
    public static int FooterY { get; set; } = 688;"""
assert old_inv_grid in src, "InventoryLayout grid block not found"
src = src.replace(old_inv_grid, new_inv_grid, 1)

with open("Client.Main/Controls/UI/Game/Hud/Classic/InventoryLayout.cs", "w", encoding="utf-8") as f:
    f.write(src)

# ------------------------------------------------------------------
# 9d-bis. InventoryControl.cs:
#         1) Parallelize Season6 texture loading (fixes slow/blank open!)
#         2) Fix DrawTexts double-scaling bug (Zen was floating at Y=599 instead of bottom Y=698!)
#         3) Clamp Show() cleanly between Top Bar & Bottom Bar + crisp Zen box in footer
# ------------------------------------------------------------------
with open("Client.Main/Controls/UI/Game/Inventory/InventoryControl.cs", "r", encoding="utf-8") as f:
    src = f.read()

old_inv_load = """            _s6Panel = await Load(UiThemeAsset.InventoryPanel);
            _s6Rect = await Load(UiThemeAsset.InventoryRect);
            _s6Circle = await Load(UiThemeAsset.InventoryCircle);
            _s6GridRow = await Load(UiThemeAsset.InventoryGridRow);
            _s6BottomBar = await Load(UiThemeAsset.InventoryBottomBar);
            _s6ButtonDark = await Load(UiThemeAsset.InventoryButtonDark);
            _s6ButtonGold = await Load(UiThemeAsset.InventoryButtonGold);
            _s6Close = await UiThemeManager.LoadThemeTextureAsync(
                "Interface/Imprint/imprint_close.OZP", "Interface/newui_exit_00.tga");

            _s6EquipmentTextures[0] = await Load(UiThemeAsset.InventoryBoxWeapon);
            _s6EquipmentTextures[1] = await Load(UiThemeAsset.InventoryBoxShield);
            _s6EquipmentTextures[2] = await Load(UiThemeAsset.InventoryBoxHelm);
            _s6EquipmentTextures[3] = await Load(UiThemeAsset.InventoryBoxArmor);
            _s6EquipmentTextures[4] = await Load(UiThemeAsset.InventoryBoxPants);
            _s6EquipmentTextures[5] = await Load(UiThemeAsset.InventoryBoxGloves);
            _s6EquipmentTextures[6] = await Load(UiThemeAsset.InventoryBoxBoots);
            _s6EquipmentTextures[7] = await Load(UiThemeAsset.InventoryBoxWings);
            _s6EquipmentTextures[8] = await Load(UiThemeAsset.InventoryBoxPet);
            _s6EquipmentTextures[9] = await Load(UiThemeAsset.InventoryBoxPend);
            _s6EquipmentTextures[10] = await Load(UiThemeAsset.InventoryBoxRing);
            _s6EquipmentTextures[11] = _s6EquipmentTextures[10];"""

new_inv_load = """            var tPanel = Load(UiThemeAsset.InventoryPanel);
            var tRect = Load(UiThemeAsset.InventoryRect);
            var tCircle = Load(UiThemeAsset.InventoryCircle);
            var tGridRow = Load(UiThemeAsset.InventoryGridRow);
            var tBottomBar = Load(UiThemeAsset.InventoryBottomBar);
            var tBtnDark = Load(UiThemeAsset.InventoryButtonDark);
            var tBtnGold = Load(UiThemeAsset.InventoryButtonGold);
            var tClose = UiThemeManager.LoadThemeTextureAsync("Interface/Imprint/imprint_close.OZP", "Interface/newui_exit_00.tga");
            var tEq0 = Load(UiThemeAsset.InventoryBoxWeapon);
            var tEq1 = Load(UiThemeAsset.InventoryBoxShield);
            var tEq2 = Load(UiThemeAsset.InventoryBoxHelm);
            var tEq3 = Load(UiThemeAsset.InventoryBoxArmor);
            var tEq4 = Load(UiThemeAsset.InventoryBoxPants);
            var tEq5 = Load(UiThemeAsset.InventoryBoxGloves);
            var tEq6 = Load(UiThemeAsset.InventoryBoxBoots);
            var tEq7 = Load(UiThemeAsset.InventoryBoxWings);
            var tEq8 = Load(UiThemeAsset.InventoryBoxPet);
            var tEq9 = Load(UiThemeAsset.InventoryBoxPend);
            var tEq10 = Load(UiThemeAsset.InventoryBoxRing);

            await Task.WhenAll(tPanel, tRect, tCircle, tGridRow, tBottomBar, tBtnDark, tBtnGold, tClose,
                tEq0, tEq1, tEq2, tEq3, tEq4, tEq5, tEq6, tEq7, tEq8, tEq9, tEq10);

            _s6Panel = tPanel.Result;
            _s6Rect = tRect.Result;
            _s6Circle = tCircle.Result;
            _s6GridRow = tGridRow.Result;
            _s6BottomBar = tBottomBar.Result;
            _s6ButtonDark = tBtnDark.Result;
            _s6ButtonGold = tBtnGold.Result;
            _s6Close = tClose.Result;
            _s6EquipmentTextures[0] = tEq0.Result;
            _s6EquipmentTextures[1] = tEq1.Result;
            _s6EquipmentTextures[2] = tEq2.Result;
            _s6EquipmentTextures[3] = tEq3.Result;
            _s6EquipmentTextures[4] = tEq4.Result;
            _s6EquipmentTextures[5] = tEq5.Result;
            _s6EquipmentTextures[6] = tEq6.Result;
            _s6EquipmentTextures[7] = tEq7.Result;
            _s6EquipmentTextures[8] = tEq8.Result;
            _s6EquipmentTextures[9] = tEq9.Result;
            _s6EquipmentTextures[10] = tEq10.Result;
            _s6EquipmentTextures[11] = _s6EquipmentTextures[10];"""
assert old_inv_load in src, "InventoryControl LoadSeason6AssetsAsync block not found"
src = src.replace(old_inv_load, new_inv_load, 1)

old_inv_show = """            // Force correct position BEFORE first draw to prevent flash on wrong side
            ForceAlignNow();
            Align = ControlAlign.None; // Prevent auto-realignment
            _networkManager?.GetCharacterState()?.ClearPendingInventoryMove(); // ensure no stale hides
            UpdateZenFromNetwork();
            RefreshInventoryContent();

            Visible = true;
            BringToFront();
            Scene.FocusControl = this;

            _zenText.Visible = IsSeason6; // the Modern theme draws the amount inside its ornate Zen field
            UpdateZenText();"""

new_inv_show = """            BuildLayoutMetrics();
            if (IsSeason6)
            {
                ControlSize = new Point(WINDOW_WIDTH, WINDOW_HEIGHT);
                ViewSize = ControlSize;
                int vw = Math.Max(WINDOW_WIDTH, UiScaler.VirtualSize.X);
                int vh = Math.Max(WINDOW_HEIGHT, UiScaler.VirtualSize.Y);
                int availH = Math.Max(420, vh - 116); // clear 38px top bar + 70px bottom bar
                Scale = Math.Clamp(availH / (float)WINDOW_HEIGHT, 0.72f, 0.85f);
                Align = ControlAlign.None;
                int dispW = (int)MathF.Round(WINDOW_WIDTH * Scale);
                int dispH = (int)MathF.Round(WINDOW_HEIGHT * Scale);
                X = Math.Clamp(vw - dispW - 14, 8, Math.Max(8, vw - dispW - 8));
                Y = Math.Clamp(42 + (availH - dispH) / 2, 42, Math.Max(42, vh - 74 - dispH));
            }
            else
            {
                ForceAlignNow();
                Align = ControlAlign.None;
            }
            _networkManager?.GetCharacterState()?.ClearPendingInventoryMove();
            UpdateZenFromNetwork();
            RefreshInventoryContent();

            Visible = true;
            BringToFront();
            if (Scene != null) Scene.FocusControl = this;

            InitializeTextEntries();
            if (_zenText != null)
            {
                _zenText.Visible = IsSeason6;
            }
            UpdateZenText();"""
assert old_inv_show in src, "InventoryControl Show block not found"
src = src.replace(old_inv_show, new_inv_show, 1)

old_inv_zen_init = """            _zenText = CreateText(new Vector2(_zenFieldRect.X + 8, _zenFieldRect.Y + _zenFieldRect.Height * 0.5f - 6f),
                                  12f, Theme.TextGold);"""
new_inv_zen_init = """            _zenText = CreateText(new Vector2(_zenFieldRect.X + 10f, _zenFieldRect.Y + (_zenFieldRect.Height - 16f) * 0.5f),
                                  12f, Theme.TextGold);"""
assert old_inv_zen_init in src, "InventoryControl InitializeTextEntries _zenText not found"
src = src.replace(old_inv_zen_init, new_inv_zen_init, 1)

# Fix double-scaling bug in DrawTexts (UiScaler.PushLocalScale already scales by Scale!)
old_inv_draw_text = """                float textScale = entry.FontScale * Scale;
                Vector2 pos = basePosition + entry.BasePosition * Scale;"""
new_inv_draw_text = """                float textScale = entry.FontScale;
                Vector2 pos = basePosition + entry.BasePosition;"""
assert old_inv_draw_text in src, "InventoryControl DrawTexts double-scale block not found"
src = src.replace(old_inv_draw_text, new_inv_draw_text, 1)

# Draw crisp dark-gold Zen field & "ZEN" label at the bottom footer in Season6 static surface
old_inv_footer_draw = """            if (IsUsableTexture(_s6BottomBar))
                spriteBatch.Draw(_s6BottomBar, FitTexture(_s6BottomBar, _footerRect), Color.White);
            else
                DrawPanel(spriteBatch, _footerRect, Theme.BgMid);"""
new_inv_footer_draw = """            if (IsUsableTexture(_s6BottomBar))
                spriteBatch.Draw(_s6BottomBar, FitTexture(_s6BottomBar, _footerRect), Color.White);
            else
                DrawPanel(spriteBatch, _footerRect, Theme.BgMid);

            // Crisp bottom Zen bar box so Zen is always clearly anchored at the bottom footer
            DrawPanel(spriteBatch, _zenFieldRect, new Color(16, 13, 20), withBorder: true);
            if (_font != null)
            {
                float zScale = 0.42f;
                var zsz = _font.MeasureString("ZEN") * zScale;
                spriteBatch.DrawString(_font, "ZEN",
                    new Vector2(_zenIconRect.X + (_zenIconRect.Width - zsz.X) / 2f, _zenFieldRect.Y + (_zenFieldRect.Height - zsz.Y) / 2f),
                    Theme.TextGold, 0f, Vector2.Zero, zScale, SpriteEffects.None, 0f);
            }"""
assert old_inv_footer_draw in src, "InventoryControl footer draw block not found"
src = src.replace(old_inv_footer_draw, new_inv_footer_draw, 1)

with open("Client.Main/Controls/UI/Game/Inventory/InventoryControl.cs", "w", encoding="utf-8") as f:
    f.write(src)

# ------------------------------------------------------------------
# 9e. ConnectionManager.cs: Enable TCP_NODELAY (NoDelay=true) to cut small-packet latency spikes!
# ------------------------------------------------------------------
with open("Client.Main/Networking/ConnectionManager.cs", "r", encoding="utf-8") as f:
    src = f.read()

old_sock = "newSocketConn = await SocketConnection.ConnectAsync(endPoint, pipeOptions);"
new_sock = "newSocketConn = await SocketConnection.ConnectAsync(endPoint, pipeOptions);\n                try { newSocketConn.Socket.NoDelay = true; } catch { }"
assert old_sock in src, "SocketConnection.ConnectAsync not found"
src = src.replace(old_sock, new_sock, 1)

with open("Client.Main/Networking/ConnectionManager.cs", "w", encoding="utf-8") as f:
    f.write(src)

# ------------------------------------------------------------------
# 9f. PK Mode Hooks (GameSceneSkillController + GameScenePlayerMenuController)
# ------------------------------------------------------------------
with open("Client.Main/Scenes/GameScene/GameSceneSkillController.cs", "r", encoding="utf-8") as f:
    src = f.read()

old_pk_skill = "(skillId == SoulBarrierSkillId ? IsPartyMember(target) : _isDuelAttackTarget(target));"
new_pk_skill = "(skillId == SoulBarrierSkillId ? IsPartyMember(target) : (_isDuelAttackTarget(target) || (Constants.MobilePkMode && !IsPartyMember(target))));"
assert old_pk_skill in src, "GameSceneSkillController CanUseSkillOnPlayer not found"
src = src.replace(old_pk_skill, new_pk_skill, 1)
with open("Client.Main/Scenes/GameScene/GameSceneSkillController.cs", "w", encoding="utf-8") as f:
    f.write(src)

with open("Client.Main/Scenes/GameScene/GameScenePlayerMenuController.cs", "r", encoding="utf-8") as f:
    src = f.read()

old_pk_menu = "bool ctrlDown = keyboardState.IsKeyDown(Keys.LeftControl) || keyboardState.IsKeyDown(Keys.RightControl);"
new_pk_menu = "bool ctrlDown = keyboardState.IsKeyDown(Keys.LeftControl) || keyboardState.IsKeyDown(Keys.RightControl) || Constants.MobilePkMode;"
assert old_pk_menu in src, "GameScenePlayerMenuController ctrlDown not found"
src = src.replace(old_pk_menu, new_pk_menu, 1)
with open("Client.Main/Scenes/GameScene/GameScenePlayerMenuController.cs", "w", encoding="utf-8") as f:
    f.write(src)

# ------------------------------------------------------------------
# 9g. Fix Floating Active Buffs & Event Timers (Never overlap Top Bar or mid-screen!)
# ------------------------------------------------------------------
with open("Client.Main/Controls/UI/Game/Buffs/ActiveBuffsPanel.cs", "r", encoding="utf-8") as f:
    src = f.read()

old_buff_anchor = """        private void UpdateAnchorPosition()
        {
            if (_locationControl == null)
            {
                return;
            }

            Point virtualSize = UiScaler.VirtualSize;
            Point anchor = _locationControl.GetBuffAnchor(_spacing + 2);

            int rightLimit = Math.Max(0, virtualSize.X - ViewSize.X - 8);
            int bottomLimit = Math.Max(0, virtualSize.Y - ViewSize.Y - 8);

            X = Math.Clamp(anchor.X, 0, rightLimit);
            Y = Math.Clamp(anchor.Y, 0, bottomLimit);
        }"""

new_buff_anchor = """        private void UpdateAnchorPosition()
        {
            Point virtualSize = UiScaler.VirtualSize;
            if (IsSeason6)
            {
                // Dock cleanly right below the 38px Top Bar on top-left so active buff icons never cover HUD buttons!
                X = 10;
                Y = 44;
                return;
            }

            if (_locationControl == null)
            {
                return;
            }

            Point anchor = _locationControl.GetBuffAnchor(_spacing + 2);

            int rightLimit = Math.Max(0, virtualSize.X - ViewSize.X - 8);
            int bottomLimit = Math.Max(0, virtualSize.Y - ViewSize.Y - 8);

            X = Math.Clamp(anchor.X, 0, rightLimit);
            Y = Math.Clamp(anchor.Y, 0, bottomLimit);
        }"""
assert old_buff_anchor in src, "ActiveBuffsPanel UpdateAnchorPosition not found"
src = src.replace(old_buff_anchor, new_buff_anchor, 1)
with open("Client.Main/Controls/UI/Game/Buffs/ActiveBuffsPanel.cs", "w", encoding="utf-8") as f:
    f.write(src)

with open("Client.Main/Controls/UI/Game/Buffs/BuffSlotControl.cs", "r", encoding="utf-8") as f:
    src = f.read()

old_buff_tip = "_showTooltip = IsMouseOver && _buff != null;"
new_buff_tip = "_showTooltip = IsMouseOver && _buff != null && (!OperatingSystem.IsAndroid() || MuGame.Instance.UiMouseState.LeftButton == Microsoft.Xna.Framework.Input.ButtonState.Pressed);"
assert old_buff_tip in src, "BuffSlotControl _showTooltip not found"
src = src.replace(old_buff_tip, new_buff_tip, 1)
with open("Client.Main/Controls/UI/Game/Buffs/BuffSlotControl.cs", "w", encoding="utf-8") as f:
    f.write(src)

for hud_path in [
    "Client.Main/Controls/UI/Game/BloodCastleTimeControl.cs",
    "Client.Main/Controls/UI/Game/EventZoneHudControl.cs",
    "Client.Main/Controls/UI/Game/InstancedEventHud.cs",
]:
    with open(hud_path, "r", encoding="utf-8") as f:
        hsrc = f.read()
    assert "Y = 10;" in hsrc, f"{hud_path} Y = 10; not found"
    hsrc = hsrc.replace("Y = 10;", "Y = 62;", 1)
    with open(hud_path, "w", encoding="utf-8") as f:
        f.write(hsrc)

with open("Client.Main/Controls/UI/Game/Hud/DevilSquareCountdownControl.cs", "r", encoding="utf-8") as f:
    src = f.read()
old_ds_align = """            Align = ControlAlign.Bottom | ControlAlign.HorizontalCenter;
            Margin = new Margin { Bottom = 110 };"""
new_ds_align = """            Align = ControlAlign.Top | ControlAlign.HorizontalCenter;
            Margin = new Margin { Top = 44 };"""
assert old_ds_align in src, "DevilSquareCountdownControl Align/Margin not found"
src = src.replace(old_ds_align, new_ds_align, 1)
with open("Client.Main/Controls/UI/Game/Hud/DevilSquareCountdownControl.cs", "w", encoding="utf-8") as f:
    f.write(src)

# ------------------------------------------------------------------
# 9h. Mobile Touch-Friendly Chat Box (640x106, Big Input + GUI Send + X Close) & Readable ChatLog
# ------------------------------------------------------------------
with open("Client.Main/Controls/UI/Game/Chat/ChatLogWindow.cs", "r", encoding="utf-8") as f:
    src = f.read()
src = src.replace("private float _fontScale = 0.40f;", "private float _fontScale = 0.46f;", 1)
with open("Client.Main/Controls/UI/Game/Chat/ChatLogWindow.cs", "w", encoding="utf-8") as f:
    f.write(src)

with open("Client.Main/Controls/UI/Game/Chat/ChatInputBoxControl.cs", "r", encoding="utf-8") as f:
    src = f.read()

src = src.replace(
    "using Microsoft.Xna.Framework.Input;",
    "using Microsoft.Xna.Framework.Input;\nusing Microsoft.Xna.Framework.Input.Touch;",
    1
)
src = src.replace(
    "private bool _isWhisperSendMode = true;",
    "private bool _isWhisperSendMode = false;\n        private bool _mobileChatTouchWasDown;\n        private int _mobileChatPressed = -1;",
    1
)

old_chat_fields_init = """            // 2. Text Input Fields
            _chatInput = TextFieldControl.Create();"""
new_chat_fields_init = """            // 2. Text Input Fields
            _chatInput = TextFieldControl.Create();
            _chatInput.Label = "Chat MU Phượng Hoàng";
            _chatInput.Placeholder = "Nhập tin nhắn hoặc lệnh (/post ...)";"""
assert old_chat_fields_init in src, "ChatInputBoxControl _chatInput create not found"
src = src.replace(old_chat_fields_init, new_chat_fields_init, 1)

old_chat_layout = """            Point size = IsSeason6
                ? UiThemeManager.Current.Metrics.ChatInputSize
                : new Point(CHATBOX_WIDTH, CHATBOX_HEIGHT);"""
new_chat_layout = """            Point size = IsSeason6
                ? new Point(640, 106)
                : new Point(CHATBOX_WIDTH, CHATBOX_HEIGHT);"""
assert old_chat_layout in src, "ChatInputBoxControl size block not found"
src = src.replace(old_chat_layout, new_chat_layout, 1)

old_chat_s6_layout = """            _chatInput.X = 10;
            _chatInput.Y = 34;
            _chatInput.ViewSize = new Point(size.X - 20, 18);
            _chatInput.FontSize = 11f;
            _chatInput.BackgroundColor = Color.Transparent;
            _chatInput.TextColor = ModernHudTheme.TextWhite;
            _whisperIdInput.X = 10;
            _whisperIdInput.Y = 34;
            _whisperIdInput.ViewSize = new Point(105, 18);
            _whisperIdInput.FontSize = 11f;
            _whisperIdInput.BackgroundColor = Color.Transparent;
            _whisperIdInput.TextColor = ModernHudTheme.TextGray;

            int buttonWidth = 39;
            int buttonHeight = 24;
            int buttonGap = 2;
            for (int i = 0; i < _typeButtons.Length; i++)
            {
                _typeButtons[i].X = 6 + i * (buttonWidth + buttonGap);
                _typeButtons[i].Y = 5;
                _typeButtons[i].ViewSize = new Point(buttonWidth, buttonHeight);
                _typeButtons[i].TileWidth = buttonWidth;
                _typeButtons[i].TileHeight = buttonHeight;
            }

            SpriteControl[] buttons =
            {
                _whisperToggleButton, _systemToggleButton, _chatLogToggleButton,
                _frameToggleButton, _sizeButton, _transparencyButton
            };
            for (int i = 0; i < buttons.Length; i++)
            {
                buttons[i].X = 6 + (_typeButtons.Length + i) * (buttonWidth + buttonGap);
                buttons[i].Y = 5;
                buttons[i].ViewSize = new Point(buttonWidth, buttonHeight);
                buttons[i].TileWidth = buttonWidth;
                buttons[i].TileHeight = buttonHeight;
            }"""

new_chat_s6_layout = """            // Mobile Classic Chat: Big touch-friendly input (516x44) + GUI send + X close + large channel buttons
            _chatInput.X = 10;
            _chatInput.Y = 50;
            _chatInput.ViewSize = new Point(size.X - 124, 44);
            _chatInput.ControlSize = _chatInput.ViewSize;
            _chatInput.FontSize = 15f;
            _chatInput.BackgroundColor = Color.Transparent;
            _chatInput.TextColor = ModernHudTheme.TextWhite;

            _whisperIdInput.X = 10;
            _whisperIdInput.Y = 50;
            _whisperIdInput.ViewSize = new Point(120, 44);
            _whisperIdInput.ControlSize = _whisperIdInput.ViewSize;
            _whisperIdInput.FontSize = 14f;
            _whisperIdInput.BackgroundColor = Color.Transparent;
            _whisperIdInput.TextColor = ModernHudTheme.TextGray;

            int buttonWidth = 78;
            int buttonHeight = 34;
            int buttonGap = 6;
            for (int i = 0; i < _typeButtons.Length; i++)
            {
                _typeButtons[i].X = 10 + i * (buttonWidth + buttonGap);
                _typeButtons[i].Y = 8;
                _typeButtons[i].ViewSize = new Point(buttonWidth, buttonHeight);
                _typeButtons[i].TileWidth = buttonWidth;
                _typeButtons[i].TileHeight = buttonHeight;
                _typeButtons[i].Interactive = false;
            }

            // Keep only LOG toggle in top row; hide redundant tiny PC-only chrome buttons on mobile
            _chatLogToggleButton.X = 10 + 4 * (buttonWidth + buttonGap);
            _chatLogToggleButton.Y = 8;
            _chatLogToggleButton.ViewSize = new Point(buttonWidth, buttonHeight);
            _chatLogToggleButton.TileWidth = buttonWidth;
            _chatLogToggleButton.TileHeight = buttonHeight;
            _chatLogToggleButton.Interactive = false;

            SpriteControl[] hiddenBtns = { _whisperToggleButton, _systemToggleButton, _frameToggleButton, _sizeButton, _transparencyButton };
            for (int i = 0; i < hiddenBtns.Length; i++)
            {
                hiddenBtns[i].X = -200;
                hiddenBtns[i].Y = -200;
                hiddenBtns[i].ViewSize = new Point(1, 1);
                hiddenBtns[i].Interactive = false;
            }"""
assert old_chat_s6_layout in src, "ChatInputBoxControl ApplyThemeLayout Season6 block not found"
src = src.replace(old_chat_s6_layout, new_chat_s6_layout, 1)

old_chat_show = """            _chatInput.Value = string.Empty; // Clear text on show.
            _chatInput.Focus();
            Scene.FocusControl = _chatInput;
            _chatInput.MoveCursorToEnd();"""
new_chat_show = """            if (IsSeason6)
            {
                ApplyThemeLayout();
                X = Math.Max(8, (UiScaler.VirtualSize.X - ViewSize.X) / 2);
                Y = 52;
                _isWhisperSendMode = false;
                _whisperIdInput.Visible = false;
            }
            _chatInput.Value = string.Empty; // Clear text on show.
            _chatInput.Focus();
            if (Scene != null) Scene.FocusControl = _chatInput;
            _chatInput.MoveCursorToEnd();"""
assert old_chat_show in src, "ChatInputBoxControl Show block not found"
src = src.replace(old_chat_show, new_chat_show, 1)

old_chat_update = """            base.Update(gameTime); // Update children (buttons, text fields).
            HandleKeyboardInput();
            UpdateVisualStates(); // Keep visual state consistent."""
new_chat_update = """            base.Update(gameTime); // Update children (buttons, text fields).
            if (IsSeason6)
                HandleMobileChatTouch();
            HandleKeyboardInput();
            UpdateVisualStates(); // Keep visual state consistent."""
assert old_chat_update in src, "ChatInputBoxControl Update block not found"
src = src.replace(old_chat_update, new_chat_update, 1)

old_chat_draw_s6 = """        private void DrawSeason6()
        {
            SpriteBatch spriteBatch = GraphicsManager.Instance.Sprite;
            Texture2D pixel = GraphicsManager.Instance.Pixel;
            SpriteFont font = GraphicsManager.Instance.Font;
            if (spriteBatch == null || pixel == null || font == null)
                return;

            Rectangle panel = DisplayRectangle;
            spriteBatch.Draw(pixel, panel, ModernHudTheme.BorderOuter * Alpha);
            Rectangle inner = new(panel.X + 1, panel.Y + 1,
                Math.Max(1, panel.Width - 2), Math.Max(1, panel.Height - 2));
            UiDrawHelper.DrawVerticalGradient(spriteBatch, inner,
                ModernHudTheme.BgDark * Alpha, ModernHudTheme.BgDarkest * Alpha);
            spriteBatch.Draw(pixel, new Rectangle(inner.X + 2, inner.Y + 2,
                Math.Max(1, inner.Width - 4), 1), ModernHudTheme.Accent * 0.8f * Alpha);

            SpriteControl[] buttons =
            {
                _typeButtons[0], _typeButtons[1], _typeButtons[2], _typeButtons[3],
                _whisperToggleButton, _systemToggleButton, _chatLogToggleButton,
                _frameToggleButton, _sizeButton, _transparencyButton
            };
            string[] labels = { "ALL", "PT", "G", "GEN", "W", "SYS", "LOG", "FR", "SZ", "A" };
            for (int i = 0; i < buttons.Length; i++)
            {
                if (!buttons[i].Visible)
                    continue;
                Rectangle rect = buttons[i].DisplayRectangle;
                bool selected = i < 4 && i == (int)_currentInputType;
                Color fill = selected ? ModernHudTheme.AccentDim : ModernHudTheme.SlotBg;
                UiDrawHelper.DrawPanel(spriteBatch, rect, fill,
                    selected ? ModernHudTheme.Accent : ModernHudTheme.BorderInner,
                    ModernHudTheme.BorderOuter);
                Vector2 labelSize = font.MeasureString(labels[i]) * 0.34f;
                spriteBatch.DrawString(font, labels[i],
                    new Vector2(rect.Center.X - labelSize.X / 2f, rect.Center.Y - labelSize.Y / 2f),
                    ModernHudTheme.TextWhite * Alpha, 0f, Vector2.Zero, 0.34f,
                    SpriteEffects.None, 0f);
            }

            DrawSeason6Field(spriteBatch, font, _whisperIdInput, _whisperIdInput.Value,
                !_isWhisperSendMode, ModernHudTheme.TextGray);
            DrawSeason6Field(spriteBatch, font, _chatInput, _chatInput.Value,
                false, ModernHudTheme.TextWhite);
        }"""

new_chat_draw_s6 = """        private Rectangle MobileChatCloseRect => new(DisplayRectangle.Right - 54, DisplayRectangle.Y + 8, 44, 34);
        private Rectangle MobileChatSendRect  => new(DisplayRectangle.Right - 106, DisplayRectangle.Y + 50, 96, 44);
        private Rectangle MobileChatInputRect => new(DisplayRectangle.X + 10, DisplayRectangle.Y + 50, DisplayRectangle.Width - 124, 44);

        private void HandleMobileChatTouch()
        {
            X = Math.Max(8, (UiScaler.VirtualSize.X - ViewSize.X) / 2);
            Y = 52;

            var panel = DisplayRectangle;
            Point pt = Point.Zero;
            bool isDown = false;
            bool justPressed = false;

            var touches = MuGame.Instance.Touch;
            if (touches.Count > 0)
            {
                for (int i = 0; i < touches.Count; i++)
                {
                    var t = touches[i];
                    if (t.State == TouchLocationState.Pressed || t.State == TouchLocationState.Moved)
                    {
                        var vp = UiScaler.ToVirtual(t.Position);
                        var p = new Point((int)vp.X, (int)vp.Y);
                        if (panel.Contains(p))
                        {
                            pt = p;
                            isDown = true;
                            if (t.State == TouchLocationState.Pressed && !_mobileChatTouchWasDown)
                                justPressed = true;
                            break;
                        }
                    }
                }
                _mobileChatTouchWasDown = isDown;
            }
            else
            {
                _mobileChatTouchWasDown = false;
                var mouse = MuGame.Instance.UiMouseState;
                var prev = MuGame.Instance.PrevUiMouseState;
                if (panel.Contains(mouse.Position))
                {
                    isDown = mouse.LeftButton == ButtonState.Pressed;
                    justPressed = isDown && prev.LeftButton == ButtonState.Released;
                    pt = mouse.Position;
                }
            }

            _mobileChatPressed = -1;
            if (!isDown)
                return;

            Scene?.SetMouseInputConsumed();

            int hit = -1;
            if (MobileChatCloseRect.Contains(pt)) hit = 100;
            else if (MobileChatSendRect.Contains(pt)) hit = 101;
            else if (MobileChatInputRect.Contains(pt)) hit = 102;
            else if (_chatLogToggleButton != null && _chatLogToggleButton.DisplayRectangle.Contains(pt)) hit = 10;
            else
            {
                for (int i = 0; i < _typeButtons.Length; i++)
                {
                    if (_typeButtons[i] != null && _typeButtons[i].DisplayRectangle.Contains(pt)) { hit = i; break; }
                }
            }

            _mobileChatPressed = hit;
            if (!justPressed || hit < 0)
                return;

            if (hit == 100)
            {
                Hide();
            }
            else if (hit == 101)
            {
                _suppressNextEnter = false;
                ProcessEnterKey();
            }
            else if (hit == 102)
            {
                _chatInput.Blur();
                _chatInput.Focus();
                if (Scene != null) Scene.FocusControl = _chatInput;
            }
            else if (hit == 10)
            {
                ToggleChatLogVisibility();
                SoundController.Instance.PlayBuffer("Sound/iButtonClick.wav");
            }
            else if (hit >= 0 && hit < _typeButtons.Length)
            {
                SetInputType((InputMessageType)hit);
                SoundController.Instance.PlayBuffer("Sound/iButtonClick.wav");
            }
        }

        private void DrawSeason6()
        {
            SpriteBatch spriteBatch = GraphicsManager.Instance.Sprite;
            Texture2D pixel = GraphicsManager.Instance.Pixel;
            SpriteFont font = GraphicsManager.Instance.Font;
            if (spriteBatch == null || pixel == null || font == null)
                return;

            Rectangle panel = DisplayRectangle;
            spriteBatch.Draw(pixel, new Rectangle(panel.X - 2, panel.Y - 2, panel.Width + 4, panel.Height + 4), Color.Black * 0.55f);
            spriteBatch.Draw(pixel, panel, new Color(18, 15, 22) * 0.96f);
            // Gold top & full bronze border
            Color gold = new Color(212, 168, 76);
            spriteBatch.Draw(pixel, new Rectangle(panel.X, panel.Y, panel.Width, 2), gold);
            spriteBatch.Draw(pixel, new Rectangle(panel.X, panel.Bottom - 1, panel.Width, 1), gold * 0.7f);
            spriteBatch.Draw(pixel, new Rectangle(panel.X, panel.Y, 1, panel.Height), gold * 0.85f);
            spriteBatch.Draw(pixel, new Rectangle(panel.Right - 1, panel.Y, 1, panel.Height), gold * 0.85f);

            // Top Row: 4 Channel Tabs + LOG + Red X Close
            SpriteControl[] topBtns = { _typeButtons[0], _typeButtons[1], _typeButtons[2], _typeButtons[3], _chatLogToggleButton };
            string[] topLabels = { "TẤT CẢ", "TỔ ĐỘI", "BANG", "GENS", "LỊCH SỬ" };
            for (int i = 0; i < topBtns.Length; i++)
            {
                if (topBtns[i] == null) continue;
                Rectangle rect = topBtns[i].DisplayRectangle;
                bool selected = (i < 4 && i == (int)_currentInputType) || (i == 4 && _chatLogWindowRef.IsChatLogVisible);
                Color bg = selected ? new Color(148, 82, 22) : new Color(34, 30, 40);
                Color bd = selected ? new Color(255, 212, 98) : new Color(110, 96, 72);
                spriteBatch.Draw(pixel, rect, bg);
                spriteBatch.Draw(pixel, new Rectangle(rect.X, rect.Y, rect.Width, 1), bd);
                spriteBatch.Draw(pixel, new Rectangle(rect.X, rect.Bottom - 1, rect.Width, 1), bd * 0.7f);
                spriteBatch.Draw(pixel, new Rectangle(rect.X, rect.Y, 1, rect.Height), bd * 0.85f);
                spriteBatch.Draw(pixel, new Rectangle(rect.Right - 1, rect.Y, 1, rect.Height), bd * 0.85f);

                float sc = 0.62f;
                Vector2 lsz = font.MeasureString(topLabels[i]) * sc;
                spriteBatch.DrawString(font, topLabels[i],
                    new Vector2(rect.Center.X - lsz.X / 2f, rect.Center.Y - lsz.Y / 2f),
                    (selected ? Color.White : new Color(216, 206, 188)), 0f, Vector2.Zero, sc, SpriteEffects.None, 0f);
            }

            // Close X Button
            var closeR = MobileChatCloseRect;
            spriteBatch.Draw(pixel, closeR, new Color(148, 32, 32));
            spriteBatch.Draw(pixel, new Rectangle(closeR.X, closeR.Y, closeR.Width, 1), new Color(245, 145, 125));
            spriteBatch.Draw(pixel, new Rectangle(closeR.X, closeR.Bottom - 1, closeR.Width, 1), new Color(245, 145, 125));
            spriteBatch.Draw(pixel, new Rectangle(closeR.X, closeR.Y, 1, closeR.Height), new Color(245, 145, 125));
            spriteBatch.Draw(pixel, new Rectangle(closeR.Right - 1, closeR.Y, 1, closeR.Height), new Color(245, 145, 125));
            {
                float xsc = 0.68f;
                var xsz = font.MeasureString("X") * xsc;
                spriteBatch.DrawString(font, "X", new Vector2(closeR.Center.X - xsz.X / 2f, closeR.Center.Y - xsz.Y / 2f), Color.White, 0f, Vector2.Zero, xsc, SpriteEffects.None, 0f);
            }

            // Big Touch Input Box
            var inR = MobileChatInputRect;
            spriteBatch.Draw(pixel, inR, new Color(10, 9, 14));
            spriteBatch.Draw(pixel, new Rectangle(inR.X, inR.Y, inR.Width, 1), new Color(165, 134, 76));
            spriteBatch.Draw(pixel, new Rectangle(inR.X, inR.Bottom - 1, inR.Width, 1), new Color(165, 134, 76));
            spriteBatch.Draw(pixel, new Rectangle(inR.X, inR.Y, 1, inR.Height), new Color(165, 134, 76));
            spriteBatch.Draw(pixel, new Rectangle(inR.Right - 1, inR.Y, 1, inR.Height), new Color(165, 134, 76));

            string rawVal = _chatInput?.Value ?? string.Empty;
            var cleanSb = new System.Text.StringBuilder(rawVal.Length);
            for (int i = 0; i < rawVal.Length; i++)
            {
                char ch = rawVal[i];
                if ((ch >= 32 && ch <= 126) || (ch >= 0x00A0 && ch <= 0x017F) || (ch >= 0x01A0 && ch <= 0x01B0) || (ch >= 0x1EA0 && ch <= 0x1EF9)) cleanSb.Append(ch);
            }
            string shown = cleanSb.Length > 0 ? cleanSb.ToString() : "Chạm vào đây để nhập tin nhắn...";
            Color txtCol = cleanSb.Length > 0 ? Color.White : new Color(140, 135, 128);
            float txtSc = 0.68f;
            var tsz = font.MeasureString(shown);
            txtSc = MathF.Min(txtSc, (inR.Width - 20f) / MathF.Max(1f, tsz.X));
            spriteBatch.DrawString(font, shown,
                new Vector2(inR.X + 10f, inR.Y + (inR.Height - tsz.Y * txtSc) / 2f),
                txtCol, 0f, Vector2.Zero, txtSc, SpriteEffects.None, 0f);

            // Big Gold GUI (Send) Button
            var sendR = MobileChatSendRect;
            bool sendPressed = _mobileChatPressed == 101;
            spriteBatch.Draw(pixel, sendR, sendPressed ? new Color(196, 102, 24) : new Color(164, 78, 20));
            spriteBatch.Draw(pixel, new Rectangle(sendR.X, sendR.Y, sendR.Width, 1), new Color(255, 218, 108));
            spriteBatch.Draw(pixel, new Rectangle(sendR.X, sendR.Bottom - 1, sendR.Width, 1), new Color(255, 218, 108));
            spriteBatch.Draw(pixel, new Rectangle(sendR.X, sendR.Y, 1, sendR.Height), new Color(255, 218, 108));
            spriteBatch.Draw(pixel, new Rectangle(sendR.Right - 1, sendR.Y, 1, sendR.Height), new Color(255, 218, 108));
            {
                float ssc = 0.72f;
                var ssz = font.MeasureString("GỬI") * ssc;
                spriteBatch.DrawString(font, "GỬI", new Vector2(sendR.Center.X - ssz.X / 2f, sendR.Center.Y - ssz.Y / 2f), Color.White, 0f, Vector2.Zero, ssc, SpriteEffects.None, 0f);
            }
        }"""
assert old_chat_draw_s6 in src, "ChatInputBoxControl DrawSeason6 block not found"
src = src.replace(old_chat_draw_s6, new_chat_draw_s6, 1)

with open("Client.Main/Controls/UI/Game/Chat/ChatInputBoxControl.cs", "w", encoding="utf-8") as f:
    f.write(src)

# ------------------------------------------------------------------
# 10. AndroidTextFieldControl.cs: Fix KeyboardInput.IsVisible double-open crash
# ------------------------------------------------------------------
with open("MuAndroid/AndroidTextFieldControl.cs", "r", encoding="utf-8") as f:
    src = f.read()

old_kbd = """            Task.Run(async () =>
            {
                var result = await KeyboardInput.Show(
                    title: Label,
                    description: Placeholder,
                    defaultText: Value,
                    usePasswordMode: MaskValue
                );

                if (result != null)
                    Value = result;
            }).ConfigureAwait(false);"""

new_kbd = """            if (KeyboardInput.IsVisible)
                return;

            _ = Task.Run(async () =>
            {
                try
                {
                    if (KeyboardInput.IsVisible)
                        return;

                    var result = await KeyboardInput.Show(
                        title: Label,
                        description: Placeholder,
                        defaultText: Value,
                        usePasswordMode: MaskValue
                    );

                    if (result != null)
                        Value = result;
                }
                catch (Exception)
                {
                    // Ignore concurrent keyboard dialog requests on Android
                }
            });"""
assert old_kbd in src
src = src.replace(old_kbd, new_kbd, 1)
with open("MuAndroid/AndroidTextFieldControl.cs", "w", encoding="utf-8") as f:
    f.write(src)

# ------------------------------------------------------------------
# 10b. MuGame.cs + GraphicsManager.cs + GraphicsQualityManager.cs:
#      Hard-clamp Android-unsafe GPU flags (MSAA/FXAA/Bloom/SSAO/ShadowMap)
#      + Auto-fallback to direct backbuffer if offscreen RT fails
#      + Log Draw exceptions & Frame 10 GPU state to MuAndroid_crash_*.txt!
# ------------------------------------------------------------------
with open("Client.Main/MuGame.cs", "r", encoding="utf-8") as f:
    src = f.read()

old_restore = """            if (!Client.Main.Diagnostics.StressHarness.Enabled || Environment.GetEnvironmentVariable("MU_STRESS_RESTORE") == "1")
                Client.Main.Controls.UI.Game.PauseMenu.Settings.SettingsPersistence.Restore();
            ApplyGraphicsOptions();"""

new_restore = """            if (!Client.Main.Diagnostics.StressHarness.Enabled || Environment.GetEnvironmentVariable("MU_STRESS_RESTORE") == "1")
                Client.Main.Controls.UI.Game.PauseMenu.Settings.SettingsPersistence.Restore();
            if (OperatingSystem.IsAndroid())
            {
                Constants.MSAA_SAMPLES = 0;
                Constants.ENABLE_WORLD_BLOOM = false;
                Constants.ENABLE_SSAO = false;
                Constants.ENABLE_SHADOW_MAPPING = false;
                Constants.ENABLE_TERRAIN_GPU_LIGHTING = false;
                Constants.DRAW_GRASS = false;
                Constants.RENDER_SCALE = Math.Clamp(Constants.RENDER_SCALE, 0.5f, 1.0f);
            }
            ApplyGraphicsOptions();"""
assert old_restore in src, "MuGame SettingsPersistence.Restore block not found"
src = src.replace(old_restore, new_restore, 1)

old_should_rt = """        private bool ShouldUseIntermediateRenderTarget()
        {
            // GameScene always renders off-screen so a late render/resource failure can"""

new_should_rt = """        private bool _androidDirectBackbufferFallback;
        private int _androidConsecutiveDrawErrors;
        private int _androidLoggedDrawErrors;
        private bool _androidLoggedDiag;

        private bool ShouldUseIntermediateRenderTarget()
        {
            if (OperatingSystem.IsAndroid() && _androidDirectBackbufferFallback)
                return false;

            // GameScene always renders off-screen so a late render/resource failure can"""
assert old_should_rt in src, "MuGame ShouldUseIntermediateRenderTarget not found"
src = src.replace(old_should_rt, new_should_rt, 1)

old_draw_catch = """                _currentDrawPhase = "Frame.Complete";
            }
            catch (Exception exception)
            {
                RecordDrawException(exception, _currentDrawPhase);
                DrawEmergencyFallbackFrame();
            }"""

new_draw_catch = """                _currentDrawPhase = "Frame.Complete";
                _androidConsecutiveDrawErrors = 0;
                if (OperatingSystem.IsAndroid() && !_androidLoggedDiag && FrameIndex >= 15)
                {
                    _androidLoggedDiag = true;
                    var pp = GraphicsDevice.PresentationParameters;
                    Constants.AndroidTraceLog?.Invoke(
                        $"v3.1 RenderDiag Frame={FrameIndex} Scene={ActiveScene?.GetType().Name} BB={pp.BackBufferWidth}x{pp.BackBufferHeight} " +
                        $"Scale={Constants.RENDER_SCALE:F2} MSAA={Constants.MSAA_SAMPLES} FXAA={GraphicsManager.Instance?.IsFXAAEnabled} " +
                        $"Bloom={Constants.ENABLE_WORLD_BLOOM} UseRT={ShouldUseIntermediateRenderTarget()} DirectUI={CanDrawInterfaceToBackBuffer()} " +
                        $"World={ActiveScene?.World?.GetType().Name}:{ActiveScene?.World?.Status}");
                }
            }
            catch (Exception exception)
            {
                RecordDrawException(exception, _currentDrawPhase);
                if (OperatingSystem.IsAndroid())
                {
                    _androidConsecutiveDrawErrors++;
                    if (_androidConsecutiveDrawErrors >= 2 && !_androidDirectBackbufferFallback)
                    {
                        _androidDirectBackbufferFallback = true;
                        Constants.AndroidTraceLog?.Invoke("v3.1 AUTO-FALLBACK: Switching to DrawSceneDirectToBackBuffer after repeated Draw exceptions!");
                    }
                }
                DrawEmergencyFallbackFrame();
            }"""
assert old_draw_catch in src, "MuGame Draw catch block not found"
src = src.replace(old_draw_catch, new_draw_catch, 1)

old_rec_ex = """        private void RecordDrawException(Exception exception, string phase)
        {
            long sequence = Interlocked.Increment(ref _drawExceptionSequence);"""

new_rec_ex = """        private void RecordDrawException(Exception exception, string phase)
        {
            long sequence = Interlocked.Increment(ref _drawExceptionSequence);
            if (OperatingSystem.IsAndroid() && _androidLoggedDrawErrors < 5)
            {
                _androidLoggedDrawErrors++;
                Constants.AndroidTraceLog?.Invoke($"DRAW EXCEPTION #{_androidLoggedDrawErrors} phase={phase} frame={FrameIndex}: {exception.GetType().Name}: {exception.Message}\\n{exception.StackTrace}");
            }"""
assert old_rec_ex in src, "MuGame RecordDrawException not found"
src = src.replace(old_rec_ex, new_rec_ex, 1)

with open("Client.Main/MuGame.cs", "w", encoding="utf-8") as f:
    f.write(src)

with open("Client.Main/Controllers/GraphicsManager.cs", "r", encoding="utf-8") as f:
    src = f.read()

old_gm_fxaa = "            InitializeFXAAEffect();"
new_gm_fxaa = """            if (OperatingSystem.IsAndroid())
            {
                IsFXAAEnabled = false;
                IsAlphaRGBEnabled = false;
            }
            InitializeFXAAEffect();"""
assert old_gm_fxaa in src, "GraphicsManager InitializeFXAAEffect not found"
src = src.replace(old_gm_fxaa, new_gm_fxaa, 1)

old_gm_msaa = "            int sampleCount = Constants.MSAA_ENABLED && !glowCanRender ? Constants.MSAA_SAMPLES : 0;"
new_gm_msaa = "            int sampleCount = OperatingSystem.IsAndroid() ? 0 : (Constants.MSAA_ENABLED && !glowCanRender ? Constants.MSAA_SAMPLES : 0);"
assert old_gm_msaa in src, "GraphicsManager sampleCount not found"
src = src.replace(old_gm_msaa, new_gm_msaa, 1)

with open("Client.Main/Controllers/GraphicsManager.cs", "w", encoding="utf-8") as f:
    f.write(src)

with open("Client.Main/Graphics/GraphicsQualityManager.cs", "r", encoding="utf-8") as f:
    src = f.read()

old_gqm_end = """            // Keep terrain GPU lighting consistent with shader usage.
            if (!Constants.ENABLE_DYNAMIC_LIGHTING_SHADER)
            {
                Constants.ENABLE_TERRAIN_GPU_LIGHTING = false;
            }"""
new_gqm_end = """            // Keep terrain GPU lighting consistent with shader usage.
            if (!Constants.ENABLE_DYNAMIC_LIGHTING_SHADER)
            {
                Constants.ENABLE_TERRAIN_GPU_LIGHTING = false;
            }

            if (OperatingSystem.IsAndroid())
            {
                Constants.MSAA_SAMPLES = 0;
                Constants.ENABLE_WORLD_BLOOM = false;
                Constants.ENABLE_SSAO = false;
                Constants.ENABLE_SHADOW_MAPPING = false;
                Constants.ENABLE_TERRAIN_GPU_LIGHTING = false;
                Constants.DRAW_GRASS = false;
                Constants.RENDER_SCALE = Math.Clamp(Constants.RENDER_SCALE, 0.5f, 1.0f);
            }"""
assert old_gqm_end in src, "GraphicsQualityManager tail not found"
src = src.replace(old_gqm_end, new_gqm_end, 1)

with open("Client.Main/Graphics/GraphicsQualityManager.cs", "w", encoding="utf-8") as f:
    f.write(src)

# ------------------------------------------------------------------
# 11. MainActivity.cs: auto-refresh old/corrupted appsettings to clean v3.1 Android config!
# ------------------------------------------------------------------
with open("MuAndroid/MainActivity.cs", "r", encoding="utf-8") as f:
    src = f.read()

if 'if (!File.Exists(dst))' in src:
    src = src.replace(
        'if (!File.Exists(dst))',
        'if (!File.Exists(dst) || !File.ReadAllText(dst).Contains("\\"ConfigSchemaVersion\\": 31") || File.ReadAllText(dst).Contains("44405") || File.ReadAllText(dst).Contains("65.21.231.121") || File.ReadAllText(dst).Contains("\\"Theme\\": \\"Modern\\""))',
        1
    )

# Wire Constants.AndroidTraceLog before MuGame starts so draw diagnostics always save to MuAndroid_crash_*.txt
old_new_game = "                _game = new Client.Main.MuGame();"
new_new_game = """                Client.Main.Constants.AndroidTraceLog = (msg) =>
                {
                    try { SaveCrashLog($"[{DateTime.Now:HH:mm:ss.fff}] {msg}"); } catch { }
                };
                _game = new Client.Main.MuGame();"""
assert old_new_game in src, "MainActivity _game = new MuGame() not found"
src = src.replace(old_new_game, new_new_game, 1)

# Fix zombie black-screen LaunchMode & add clean OnResume / OnDestroy lifecycle in MainActivity.cs
src = src.replace("LaunchMode = LaunchMode.SingleInstance,", "LaunchMode = LaunchMode.SingleTop,", 1)
old_perm = "        public override void OnRequestPermissionsResult(int req, string[] p, Permission[] res)"
new_lifecycle = """        protected override void OnResume()
        {
            base.OnResume();
            try { HideSystemUI(); } catch { }
        }

        protected override void OnDestroy()
        {
            base.OnDestroy();
            if (IsFinishing)
            {
                try { _game?.Dispose(); } catch { }
                try { Android.OS.Process.KillProcess(Android.OS.Process.MyPid()); } catch { }
            }
        }

        public override void OnRequestPermissionsResult(int req, string[] p, Permission[] res)"""
assert old_perm in src, "OnRequestPermissionsResult marker not found"
src = src.replace(old_perm, new_lifecycle, 1)

old_hook = "// Global crash handler"
new_hook = '''// Android crash logger (v3.1 MU Phuong Hoang - Android GPU Clamp + Config Reset + Backbuffer Fallback)
            Android.Runtime.AndroidEnvironment.UnhandledExceptionRaiser += (_, args) =>
            {
                SaveCrashLog($"=== ANDROID UNHANDLED EXCEPTION ===\\n{args.Exception}");
            };
            // Global crash handler'''
assert old_hook in src
src = src.replace(old_hook, new_hook, 1)
with open("MuAndroid/MainActivity.cs", "w", encoding="utf-8") as f:
    f.write(src)

print("All v3.4 MU Phuong Hoang (Inventory Fix + PK Toggle + Mobile Chat + Clean Timers) patches applied cleanly!")
# ------------------------------------------------------------------
# 12. MU Phuong Hoang v3.5 — Full Vietnamese Localization (Goi A)
#     12a. Enable full Vietnamese Unicode glyphs in all Arial*.spritefont files
#     12b. Localize GlobalText.cs (400+ item options, tooltips, jewel/box descriptions)
#     12c. Localize ItemDatabase.cs (Common Jewels, Potions, Event Tickets, Wings, Boxes)
#     12d. Localize all in-game UI screens, menus, settings, dialogs, and events
# ------------------------------------------------------------------
import glob, os

# 12a. Add Vietnamese CharacterRegions to every Arial*.spritefont
vn_regions = """      <!-- Latin Extended-B (Vietnamese O-horn, U-horn) -->
      <CharacterRegion>
        <Start>&#x01A0;</Start>
        <End>&#x01B0;</End>
      </CharacterRegion>
      <!-- Latin Extended Additional (Vietnamese precomposed diacritics) -->
      <CharacterRegion>
        <Start>&#x1EA0;</Start>
        <End>&#x1EF9;</End>
      </CharacterRegion>
    </CharacterRegions>"""

font_count = 0
for sf_path in sorted(glob.glob("Client.Main/MGContent/Arial*.spritefont")):
    with open(sf_path, "r", encoding="utf-8-sig") as f:
        sf_xml = f.read()
    if "&#x1EA0;" not in sf_xml:
        assert "    </CharacterRegions>" in sf_xml, f"Missing </CharacterRegions> in {sf_path}"
        sf_xml = sf_xml.replace("    </CharacterRegions>", vn_regions, 1)
        with open(sf_path, "w", encoding="utf-8-sig") as f:
            f.write(sf_xml)
        font_count += 1
print(f"[v3.5] Patched {font_count} Arial*.spritefont files with full Vietnamese Unicode glyphs.")

# 12b. GlobalText.cs — Vietnamese Item Options & Tooltips (preserving %d/%s/%u/%% tokens)
with open("Client.Main/Core/Utilities/GlobalText.cs", "r", encoding="utf-8") as f:
    gt_src = f.read()

vn_global_text_dict = r"""
        private static readonly Dictionary<int, string> VietnameseOverrides = new()
        {
            [40] = "Sát thương 1 tay",
            [41] = "Sát thương 2 tay",
            [42] = "Sát thương phép thuật",
            [61] = "Trang bị cho: %s",
            [63] = "Giá bán: %s",
            [64] = "Tốc độ tấn công: %d",
            [65] = "Phòng thủ: %d",
            [66] = "Kháng phép: %d",
            [67] = "Tỉ lệ phòng thủ: %d",
            [68] = "Tốc độ di chuyển: %d",
            [69] = "Số lượng: %d",
            [70] = "Sinh lực: %d",
            [71] = "Độ bền: [%d/%d]",
            [72] = "Kháng %s: %d",
            [73] = "Yêu cầu Sức mạnh: %d",
            [74] = "(thiếu %d)",
            [75] = "Yêu cầu Nhanh nhẹn: %d",
            [76] = "Yêu cầu Cấp độ: %d",
            [77] = "Yêu cầu Năng lượng: %d",
            [78] = "Tăng tốc độ di chuyển",
            [79] = "Tăng %d%% sức mạnh phép thuật",
            [80] = "Kỹ năng Phòng thủ (Mana: %d)",
            [81] = "Kỹ năng Chém Bổ (Mana: %d)",
            [82] = "Kỹ năng Đâm Xoáy (Mana: %d)",
            [83] = "Kỹ năng Chém Ngược (Mana: %d)",
            [84] = "Kỹ năng Chém Xoáy (Mana: %d)",
            [85] = "Kỹ năng Chém Liên Hoàn (Mana: %d)",
            [86] = "Kỹ năng Bắn 3 Tia (Mana: %d)",
            [87] = "May mắn (tỉ lệ ép Ngọc Tâm Linh +25%%)",
            [88] = "Tăng sát thương +%d",
            [89] = "Tăng sát thương phép +%d",
            [90] = "Tăng tỉ lệ phòng thủ +%d",
            [91] = "Tăng phòng thủ +%d",
            [92] = "Tự động hồi phục HP %d%%",
            [93] = "Tăng tốc độ bơi",
            [94] = "May mắn (tỉ lệ sát thương chí mạng +5%%)",
            [95] = "Độ bền: [%d]",
            [98] = "Kỹ năng Chém Sức Mạnh (Mana: %d)",
            [101] = "Trái Tim",
            [102] = "Ngọc",
            [103] = "Nhẫn Biến Hình",
            [105] = "Ngôi Sao May Mắn",
            [106] = "Pháo Hoa",
            [107] = "Trái Tim Tình Yêu",
            [108] = "Cành Ô Liu Tình Yêu",
            [109] = "Huy Chương Bạc",
            [110] = "Huy Chương Vàng",
            [111] = "Hộp Thiên Đường",
            [112] = "Khi ném ra đất, bạn sẽ nhận",
            [113] = "[Rena/Zen/Ngọc/Trang bị]",
            [114] = "ngẫu nhiên một vật phẩm trên.",
            [115] = "Hộp Kundun",
            [117] = "Trái Tim Chúa Tể",
            [119] = "Nộp cho NPC để đăng ký sự kiện",
            [157] = "Dịch chuyển tới khu vực tương ứng sau %d giây",
            [159] = "Thông tin dòng tính năng",
            [179] = "Kỹ năng riêng của DK",
            [201] = "Kinh nghiệm: %u/%u",
            [203] = "Sát thương (tỉ lệ): %d~%d (%d)",
            [238] = "Chi phí sửa chữa: %s",
            [368] = "Cấp độ",
            [423] = "Bạn không đủ Zen.",
            [571] = "Ném ra đất để nhận Zen hoặc vật phẩm",
            [572] = "Dùng để nâng cấp trang bị lên đến +6",
            [573] = "Dùng để nâng cấp trang bị lên +7, +8, +9",
            [574] = "Dùng để kết hợp vật phẩm tại Máy Xoay Chaos",
            [576] = "Tăng 30%% sát thương vật lý & phép thuật",
            [577] = "Tăng %d%% sát thương",
            [578] = "Hấp thụ %d%% sát thương",
            [579] = "Tăng tốc độ di chuyển",
            [619] = "Dùng để tạo Trái Cây tăng điểm tiềm năng",
            [620] = "Hoàn Hảo",
            [621] = "Tăng 1 cấp dòng tính năng trang bị",
            [622] = "Tăng tối đa HP +4%%",
            [623] = "Tăng tối đa Mana +4%%",
            [624] = "Giảm sát thương +4%%",
            [625] = "Phản hồi sát thương +5%%",
            [626] = "Tăng tỉ lệ tránh đòn +10%%",
            [627] = "Tăng 30%% lượng Zen rơi ra khi đánh quái",
            [628] = "Tỉ lệ sát thương hoàn hảo +10%%",
            [629] = "Tăng sát thương +Cấp độ/20",
            [630] = "Tăng sát thương +%d%%",
            [631] = "Tăng sát thương phép +Cấp độ/20",
            [632] = "Tăng sát thương phép +%d%%",
            [633] = "Tăng tốc độ tấn công (phép thuật) +%d",
            [634] = "Hồi phục HP/8 khi tiêu diệt quái",
            [635] = "Hồi phục Mana/8 khi tiêu diệt quái",
            [636] = "Tăng ngẫu nhiên 1~3 điểm tiềm năng",
            [637] = "Nguyên liệu ghép Vé Quảng Trường Quỷ",
            [638] = "Thời gian còn lại sẽ hiển thị",
            [639] = "khi chạm/nhấn chuột phải vào vật phẩm.",
            [698] = "Yêu cầu Mệnh lệnh: %d",
            [730] = "Vật phẩm nhiệm vụ",
            [731] = "Không thể cất vào rương.",
            [732] = "Không thể giao dịch.",
            [733] = "Không thể bán.",
            [737] = "Cấp Master",
            [739] = "Tăng tối đa HP +%d",
            [740] = "Tăng HP +%d",
            [741] = "Tăng Mana +%d",
            [742] = "Loại bỏ phòng thủ đối phương %d%%",
            [743] = "Tăng tối đa AG +%d",
            [744] = "Hấp thụ thêm %d%% sát thương",
            [745] = "Kỹ năng Xung Kích (Mana: %d)",
            [746] = "Tăng tỉ lệ đỡ đòn 10%%",
            [748] = "Nguyên liệu nâng cấp Cánh",
            [810] = "Đá",
            [811] = "Gậy Thiên Sứ",
            [812] = "Kiếm Thiên Sứ",
            [813] = "Dùng trong sự kiện trực tuyến",
            [814] = "Dùng để vào sự kiện Huyết Lâu (Blood Castle)",
            [815] = "Trả cho Thiên Sứ để nhận phần thưởng",
            [816] = "Nguyên liệu ghép Áo Choàng Tàng Hình (Vé BC)",
            [817] = "Nỏ Thiên Sứ",
            [906] = "Nhẫn Vinh Quang",
            [907] = "Đá Bóng Tối",
            [920] = "Kỹ năng Bắn 4 Tia (Mana: %d)",
            [922] = "Nhẫn Chiến Binh",
            [924] = "Có thể ném ra đất từ cấp %d",
            [926] = "Không thể sửa chữa",
            [928] = "Nhẫn Chiến Binh",
            [929] = "Nhẫn Danh Dự",
            [935] = "Cấp tối thiểu",
            [936] = "Chi phí",
            [950] = "Tăng Sức mạnh +%d",
            [951] = "Tăng Nhanh nhẹn +%d",
            [952] = "Tăng Năng lượng +%d",
            [953] = "Tăng Thể lực +%d",
            [954] = "Tăng Mệnh lệnh +%d",
            [959] = "Tăng phòng thủ +%d",
            [960] = "Tăng tối đa HP +%d",
            [961] = "Tăng tối đa Mana +%d",
            [970] = "Loại bỏ phòng thủ đối phương %d%%",
            [983] = "Tăng sát thương vũ khí 2 tay +%d%%",
            [984] = "Tăng phòng thủ khi dùng khiên +%d%%",
            [985] = "Tăng Sức mạnh +%d",
            [986] = "Tăng Nhanh nhẹn +%d",
            [987] = "Tăng Thể lực +%d",
            [988] = "Tăng Năng lượng +%d",
            [1087] = "Tăng tối đa Mana +%d%%",
            [1088] = "Tăng tối đa AG +%d%%",
            [1089] = "Bộ Thần",
            [1098] = "Đá Tình Bạn",
            [1099] = "Dùng trong sự kiện Kết Bạn.",
            [1101] = "Chạm/nhấn chuột phải để đặt giá bán",
            [1123] = "Chỉ sử dụng từ cấp %d trở lên.",
            [1157] = "Nhấn chuột phải để tham gia.",
            [1165] = "Tăng sát thương thuộc tính",
            [1180] = "Biểu tượng Kundun +%d",
            [1182] = "Có thể tạo Bản Đồ Mất Tích (Kalima).",
            [1183] = "Cần thêm %d mảnh để tạo Bản Đồ Kalima.",
            [1184] = "Ném ra đất để mở cổng vào Kalima.",
            [1186] = "Kỹ năng Sóng Lực (Mana: %d)",
            [1187] = "Chiến Mã (Dark Horse)",
            [1188] = "Tăng %d tầm đánh",
            [1189] = "Kỹ năng Địa Chấn (Mana: %d)",
            [1201] = "Kỹ năng riêng của Dark Lord",
            [1210] = "Kỹ năng Thương Dài (Mana: %d)",
            [1214] = "Quạ Tinh (Dark Raven)",
            [1215] = "Dùng để hồi sinh Chiến Mã",
            [1216] = "Dùng để hồi sinh Quạ Tinh",
            [1234] = "Tăng sức tấn công thú nuôi +%d%%",
            [1235] = "Huy Hiệu Hoàng Tộc",
            [1236] = "Nguyên liệu ghép Áo Choàng Chúa Tể & Chiến Binh",
            [1289] = "Chế tạo và nâng cấp vật phẩm Công Thành",
            [1290] = "Dấu Ấn Chúa Tể (Rena)",
            [1291] = "Dùng để đăng ký Công Thành Chiến",
            [1413] = "Thuốc Ước Nguyện (Bless)",
            [1414] = "Thuốc Tâm Linh (Soul)",
            [1416] = "Cuộn Giấy Hộ Vệ",
            [1417] = "Hiệu ứng tăng +20%% sát thương",
            [1418] = "Thời hạn 60 giây",
            [1419] = "Chỉ áp dụng cho cổng thành và tượng",
            [1460] = "Cung Thủ",
            [1461] = "Thương Binh",
            [1462] = "Đặt Đá Hồi Sinh",
            [1472] = "Tăng tốc độ tấn công +20",
            [1620] = "Giá mua: %s (%s)",
            [1638] = "Tăng +8 tốc độ hồi phục AG",
            [1639] = "Tăng kháng Sét và Băng",
            [1650] = "Túi May Mắn Xanh",
            [1651] = "Túi May Mắn Đỏ",
            [1652] = "Vé vào cửa miễn phí Kalima",
            [1653] = "Tăng Thể lực",
            [1665] = "Nguyên liệu ép Cánh Cấp 3.",
            [1673] = "Phản hồi %d%% sức tấn công của đối phương",
            [1674] = "Tỉ lệ %d%% hồi phục hoàn toàn HP",
            [1675] = "Tỉ lệ %d%% hồi phục hoàn toàn Mana",
            [1695] = "Kỹ năng Nổ Lửa (Mana: %d)",
            [1696] = "Kỹ năng Cầu Hồn (Mana: %d)",
            [1697] = "Tăng sát thương nguyền rủa +%d",
            [1789] = "Kỹ năng Ô Nhiễm (Mana: %d)",
            [1819] = "Gồm %d viên %s đã nén",
            [1820] = "Giải nén tại NPC Lahap để sử dụng",
            [1860] = "Tăng %d%% sát thương cuối",
            [1861] = "Hấp thụ %d%% sát thương cuối",
            [1863] = "+Hủy Diệt",
            [1864] = "+Bảo Hộ",
            [1866] = "+Ảo Ảnh",
            [1867] = "Tăng thêm %d HP",
            [1868] = "Tăng thêm %d Mana",
            [1869] = "Tăng thêm %d Tấn công",
            [1870] = "Tăng thêm %d Phép thuật",
            [1871] = "Sói Hoàng Kim (Golden Fenrir)",
            [1872] = "Phiên bản đặc biệt dành cho Anh Hùng MU",
            [1887] = "Nộp cho NPC để nhận nhiều phần quà.",
            [1900] = "Mệnh lệnh",
            [1908] = "Chỉ dùng khi đã tháo trang bị.",
            [1910] = "Giảm ngẫu nhiên 1~9 điểm tiềm năng",
            [1917] = "Dùng ghép Mảnh Sừng Sói Tinh.",
            [1918] = "Dùng ghép Sừng Gãy Sói Tinh.",
            [1919] = "Có thể chế tạo Sói Tinh (Fenrir) tại Máy Xoay Chaos.",
            [1920] = "Trang bị để triệu hồi Sói Tinh (Fenrir).",
            [1928] = "Kỹ năng Bão Plasma (Mana: %d)",
            [1929] = "Kỹ năng sẽ mạnh hơn khi nâng cấp.",
            [1930] = "Yêu cầu Thể lực: %d",
            [2011] = "Ném ra đất để nhận quà.",
            [2012] = "Hộp Kẹo Tím",
            [2013] = "Hộp Kẹo Cam",
            [2014] = "Hộp Kẹo Xanh",
            [2188] = "Tăng tối đa HP +%d",
            [2207] = "Thẻ vào Tháp Tinh Luyện Kanturu.",
            [2208] = "Đá thô cần tinh luyện tại Tháp Kanturu",
            [2209] = "Dùng để gia cường dòng vàng cho trang bị",
            [2210] = "Tăng cấp dòng gia cường Đá Tạo Hóa.",
            [2225] = "Thể lực +%d",
            [2229] = "Tăng tốc độ đánh +%d",
            [2230] = "Tăng sức tấn công +%d",
            [2231] = "Tăng phòng thủ +%d",
            [2244] = "Ném ra đất để bắn pháo hoa.",
            [2250] = "Tăng tỉ lệ kết hợp (không vượt mức tối đa).",
            [2253] = "Tăng %d%% điểm kinh nghiệm (EXP)",
            [2254] = "Tăng %d%% tỉ lệ rơi đồ",
            [2256] = "Tăng điểm kinh nghiệm nhận được.",
            [2257] = "Tăng điểm kinh nghiệm và tỉ lệ rơi đồ.",
            [2258] = "Tạm khóa nhận kinh nghiệm.",
            [2259] = "Cho phép vào %s.",
            [2260] = "Số lần sử dụng: %d",
            [2261] = "Kết hợp để nhận vật phẩm đặc biệt.",
            [2296] = "Tăng %d%% tỉ lệ kết hợp thành công",
            [2297] = "Có thể dùng cửa sổ Dịch Chuyển.",
            [2298] = "Ngày",
            [2299] = "Giờ",
            [2300] = "Phút",
            [2301] = "Giây",
            [2302] = "Khả dụng",
            [2308] = "Dưới 1 phút",
            [2323] = "Hộp quà đặc biệt từ BQT.",
            [2510] = "Tẩy điểm tiềm năng.",
            [2511] = "Điểm tẩy: %d",
            [2532] = "Tăng sức tấn công +40",
            [2549] = "Tăng 700 Mana tối đa",
            [2550] = "Tăng 700 HP tối đa",
            [2559] = "Hồi ngay 65%% HP.",
            [2566] = "Không nhận EXP Master khi đang dùng vật phẩm này.",
            [2567] = "Không áp dụng cho",
            [2568] = "nhân vật cấp Master.",
            [2569] = "Tăng tự động hồi phục HP +%d%%",
            [2571] = "Tăng tự động hồi phục Mana +%d%%",
            [2573] = "Khi ép trang bị từ +10 đến +15",
            [2574] = "bảo vệ vật phẩm không bị mất nếu thất bại.",
            [2575] = "Tăng 40%% Sát thương & Phép thuật",
            [2576] = "Tăng +10 Tốc độ tấn công",
            [2577] = "Giảm 30%% sát thương từ quái vật",
            [2578] = "Tăng +50 HP tối đa",
            [2580] = "Tăng 20%% Sát thương chí mạng",
            [2581] = "Tăng 20%% Sát thương hoàn hảo",
            [2600] = "Tự động nhặt Zen xung quanh.",
            [2650] = "Khảm Ngọc (Socket)",
            [2652] = "Chưa khảm ngọc",
            [2653] = "Nguyên tố: %s",
            [2654] = "Cấp độ: %d",
            [2655] = "Ô khảm %d: %s",
            [2656] = "Dòng thưởng bộ Socket",
            [2708] = "Đặt vào Máy Xoay Chaos khi ép đồ +10~+15.",
            [2709] = "Tự động thêm ngẫu nhiên Skill/May mắn/Tính năng.",
            [2714] = "Bảo vệ EXP và trang bị khi nhân vật tử vong.",
            [2715] = "Giữ nguyên độ bền trang bị trong thời gian hiệu lực.",
            [2729] = "Không bị phạt khi tử vong.",
            [2730] = "Không giảm độ bền trang bị",
            [2743] = "Biến hình thành Gấu Trúc (Panda).",
            [2744] = "Tăng 50%% lượng Zen rơi ra",
            [2745] = "Tăng Sát thương/Phép/Nguyền rủa +30",
            [2746] = "Tự động nhặt Zen xung quanh bạn.",
            [2747] = "Tăng 50%% điểm kinh nghiệm (EXP)",
            [2748] = "Tăng Phòng thủ +50",
            [2968] = "Tăng tối đa AG + Cấp độ",
            [2969] = "Tăng tối đa SD + Cấp độ x 10",
            [2970] = "Tăng tới %d%% EXP theo số thành viên Tổ đội.",
            [2972] = "Hộp chứa nhiều vật phẩm ngẫu nhiên.",
            [3018] = "Tăng tỉ lệ rơi đồ.",
            [3058] = "Tăng tối đa Mana +4%%",
            [3065] = "Trang bị để biến hình thành Chiến Binh Xương.",
            [3066] = "Tăng Sát thương/Phép/Nguyền rủa +40",
            [3067] = "Đeo cùng Thú Xương (Pet Skeleton)",
            [3068] = "tăng 20%% Sát thương, Phép thuật và Nguyền rủa",
            [3069] = "Tăng +10 Tốc độ tấn công",
            [3070] = "và tăng 30%% EXP.",
            [3071] = "Đeo cùng Nhẫn Biến Hình Xương",
            [3072] = "tăng thêm 30%% EXP.",
            [3084] = "Nhấn chuột phải để sử dụng.",
            [3088] = "Không thể đeo cùng Nhẫn Biến Hình khác",
            [3115] = "Chỉ dành cho Dark Lord.",
            [3127] = "Hạn sử dụng 7 ngày",
            [3153] = "Kỹ năng Liên Hoàn Cước (Mana: %d)",
            [3154] = "Kỹ năng Mãnh Long Quyền (Mana: %d)",
            [3265] = "Ngày hết hạn",
            [3266] = "Vật phẩm đã hết hạn",
            [3267] = "Hồi ngay 65%% SD.",
            [3305] = "Ngọc dùng sửa trang bị May Mắn.",
        };
"""

assert "            return result;\n        }" in gt_src, "GlobalText Load return not found"
gt_src = gt_src.replace(
    "        private static Dictionary<int, string> Load()",
    vn_global_text_dict + "\n        private static Dictionary<int, string> Load()",
    1,
)
gt_src = gt_src.replace(
    "            return result;\n        }",
    "            foreach (var kv in VietnameseOverrides)\n                result[kv.Key] = kv.Value;\n            return result;\n        }",
    1,
)
with open("Client.Main/Core/Utilities/GlobalText.cs", "w", encoding="utf-8") as f:
    f.write(gt_src)
print("[v3.5] Patched GlobalText.cs with Vietnamese item options & tooltips.")

# 12c. ItemDatabase.cs — Localize Common Jewels, Potions, Event Tickets, Wings, Boxes (Goi A)
with open("Client.Main/Core/Utilities/ItemDatabase.cs", "r", encoding="utf-8") as f:
    idb_src = f.read()

vn_item_names_dict = r"""
        private static readonly Dictionary<(byte Group, short Id), string> VietnameseCommonNames = new()
        {
            // Wings (Group 12)
            [(12, 0)] = "Cánh Tiên (W1 Elf)",
            [(12, 1)] = "Cánh Thiên Thần (W1 DW)",
            [(12, 2)] = "Cánh Quỷ (W1 DK)",
            [(12, 3)] = "Cánh Thánh Nữ (W2 Elf)",
            [(12, 4)] = "Cánh Linh Hồn (W2 DW)",
            [(12, 5)] = "Cánh Rồng (W2 DK)",
            [(12, 6)] = "Cánh Bóng Đêm (W2 MG)",
            [(12, 15)] = "Ngọc Hỗn Nguyên (Chaos)",
            [(12, 30)] = "Cụm Ngọc Ước Nguyện (Bless)",
            [(12, 31)] = "Cụm Ngọc Tâm Linh (Soul)",
            [(12, 32)] = "Hộp Ruy Băng Đỏ",
            [(12, 33)] = "Hộp Ruy Băng Xanh Lá",
            [(12, 34)] = "Hộp Ruy Băng Xanh Dương",
            [(12, 36)] = "Cánh Cuồng Phong (W3 DK)",
            [(12, 37)] = "Cánh Thời Không (W3 DW)",
            [(12, 38)] = "Cánh Ảo Ảnh (W3 Elf)",
            [(12, 39)] = "Cánh Hủy Diệt (W3 MG)",
            [(12, 40)] = "Áo Choàng Đế Vương (W3 DL)",
            [(12, 41)] = "Cánh Lời Nguyền (W1 Sum)",
            [(12, 42)] = "Cánh Tuyệt Vọng (W2 Sum)",
            [(12, 43)] = "Cánh Không Gian (W3 Sum)",
            [(12, 49)] = "Áo Choàng Chiến Binh (W2 RF)",
            [(12, 50)] = "Áo Choàng Bá Chủ (W3 RF)",
            [(12, 130)] = "Áo Choàng Chúa Tể Nhỏ",
            [(12, 131)] = "Cánh Lời Nguyền Nhỏ",
            [(12, 132)] = "Cánh Tiên Nhỏ",
            [(12, 133)] = "Cánh Thiên Thần Nhỏ",
            [(12, 134)] = "Cánh Quỷ Nhỏ",
            [(12, 135)] = "Áo Choàng Chiến Binh Nhỏ",
            [(12, 136)] = "Cụm Ngọc Sinh Mệnh (Life)",
            [(12, 137)] = "Cụm Ngọc Sáng Tạo (Creation)",
            [(12, 138)] = "Cụm Ngọc Hộ Mệnh (Guardian)",
            [(12, 139)] = "Cụm Đá Nguyên Thủy",
            [(12, 140)] = "Cụm Đá Tạo Hóa (Harmony)",
            [(12, 141)] = "Cụm Ngọc Hỗn Nguyên (Chaos)",
            [(12, 142)] = "Cụm Đá Tinh Luyện Thấp",
            [(12, 143)] = "Cụm Đá Tinh Luyện Cao",
            // Helpers, Tickets & Wings Materials (Group 13)
            [(13, 0)] = "Thiên Thần Hộ Mệnh",
            [(13, 1)] = "Tiểu Quỷ (Imp)",
            [(13, 2)] = "Kỳ Lân (Uniria)",
            [(13, 3)] = "Quái Điểu (Dinorant)",
            [(13, 4)] = "Chiến Mã (Dark Horse)",
            [(13, 5)] = "Quạ Tinh (Dark Raven)",
            [(13, 11)] = "Đá Hồi Sinh",
            [(13, 14)] = "Lông Vũ",
            [(13, 15)] = "Trái Cây Tăng Điểm",
            [(13, 16)] = "Thư Thiên Sứ (Nguyên liệu BC)",
            [(13, 17)] = "Nanh Máu (Nguyên liệu BC)",
            [(13, 18)] = "Áo Choàng Tàng Hình (Vé BC)",
            [(13, 29)] = "Áo Giáp Vệ Binh (Vé CC)",
            [(13, 30)] = "Áo Choàng Chúa Tể (W2 DL)",
            [(13, 37)] = "Sói Tinh (Fenrir)",
            [(13, 51)] = "Cuộn Giấy Máu (Vé IT)",
            [(13, 52)] = "Ngọn Lửa Condor",
            [(13, 53)] = "Lông Vũ Condor",
            // Potions, Jewels, Tickets & Boxes (Group 14)
            [(14, 0)] = "Táo Hồi Máu",
            [(14, 1)] = "Bình Máu Nhỏ",
            [(14, 2)] = "Bình Máu Vừa",
            [(14, 3)] = "Bình Máu Lớn",
            [(14, 4)] = "Bình Mana Nhỏ",
            [(14, 5)] = "Bình Mana Vừa",
            [(14, 6)] = "Bình Mana Lớn",
            [(14, 8)] = "Thuốc Giải Độc",
            [(14, 9)] = "Rượu Mạnh",
            [(14, 10)] = "Giấy Về Thành",
            [(14, 11)] = "Hộp May Mắn",
            [(14, 13)] = "Ngọc Ước Nguyện (Bless)",
            [(14, 14)] = "Ngọc Tâm Linh (Soul)",
            [(14, 16)] = "Ngọc Sinh Mệnh (Life)",
            [(14, 17)] = "Mắt Quỷ (Nguyên liệu DS)",
            [(14, 18)] = "Chìa Khóa Quỷ (Nguyên liệu DS)",
            [(14, 19)] = "Vé Quảng Trường Quỷ (DS)",
            [(14, 22)] = "Ngọc Sáng Tạo (Creation)",
            [(14, 31)] = "Ngọc Hộ Mệnh (Guardian)",
            [(14, 32)] = "Hộp Socola Hồng",
            [(14, 33)] = "Hộp Socola Đỏ",
            [(14, 34)] = "Hộp Socola Xanh",
            [(14, 35)] = "Bình SD Nhỏ",
            [(14, 36)] = "Bình SD Vừa",
            [(14, 37)] = "Bình SD Lớn",
            [(14, 38)] = "Bình Phức Hợp Nhỏ",
            [(14, 39)] = "Bình Phức Hợp Vừa",
            [(14, 40)] = "Bình Phức Hợp Lớn",
            [(14, 41)] = "Đá Nguyên Thủy (Gemstone)",
            [(14, 42)] = "Đá Tạo Hóa (Harmony)",
            [(14, 43)] = "Đá Tinh Luyện Cấp Thấp",
            [(14, 44)] = "Đá Tinh Luyện Cấp Cao",
        };
"""

idb_anchor = "                    var itemName = Constants.DATA_TEXT_ENCODING\n            .GetString(item.szItemName)\n            .TrimEnd('\\0');"
assert idb_anchor in idb_src, "ItemDatabase itemName anchor not found"
idb_src = idb_src.replace(
    "        private static readonly Dictionary<(byte, short), string> ModelOverrides = new()",
    vn_item_names_dict + "\n        private static readonly Dictionary<(byte, short), string> ModelOverrides = new()",
    1,
)
idb_src = idb_src.replace(
    idb_anchor,
    idb_anchor + "\n                    if (VietnameseCommonNames.TryGetValue(key, out var vnName))\n                        itemName = vnName;",
    1,
)
with open("Client.Main/Core/Utilities/ItemDatabase.cs", "w", encoding="utf-8") as f:
    f.write(idb_src)
print("[v3.5] Patched ItemDatabase.cs with Vietnamese names for Jewels, Potions, Tickets, Wings & Boxes.")

# 12d. Batch UI String Localization across all Screens, Menus, Settings & Dialogs
ui_translations = {
    "Client.Main/Controls/UI/MessageWindow.cs": [
        ('"OK"', '"ĐỒNG Ý"'),
    ],
    "Client.Main/Controls/UI/RequestDialog.cs": [
        ('"Accept"', '"Đồng ý"'),
        ('"Reject"', '"Từ chối"'),
    ],
    "Client.Main/Controls/UI/SelectCharacter/ClassicCharacterSelectionControl.cs": [
        ('"Vacant Character Slot"', '"Ô Nhân Vật Trống"'),
        ('"START GAME"', '"VÀO GAME"'),
        ('"Commoner"', '"Thường dân"'),
    ],
    "Client.Main/Controls/UI/SelectCharacter/CharacterRosterWindow.cs": [
        ('"CHARACTERS"', '"NHÂN VẬT"'),
        ('"{_slots.Count} / {MaxSlots} characters"', '"{_slots.Count} / {MaxSlots} nhân vật"'),
        ('"Delete"', '"Xóa"'),
        ('"Create Character"', '"Tạo Nhân Vật"'),
    ],
    "Client.Main/Controls/UI/SelectCharacter/CharacterClasses.cs": [
        ('"Masters of destructive magic.\\nHigh magic damage, low defense."', '"Bậc thầy phép thuật hủy diệt.\\nSát thương phép cao, phòng thủ thấp."'),
        ('"Warriors of strength and honor.\\nHigh health and physical damage."', '"Chiến binh sức mạnh và danh dự.\\nHP cao, sát thương cận chiến mạnh."'),
        ('"Agile archers and healers.\\nHigh agility, support abilities."', '"Cung thủ nhanh nhẹn và hỗ trợ.\\nTốc độ cao, nhiều kỹ năng buff."'),
        ('"Hybrid warriors with magic.\\nBalanced melee and magic skills."', '"Chiến binh lai giữa kiếm và phép.\\nCân bằng cận chiến và phép thuật."'),
        ('"Commanders with dark powers.\\nSummons pets and commands armies."', '"Thủ lĩnh mang sức mạnh bóng tối.\\nTriệu hồi Chiến Mã và Quạ Tinh."'),
        ('"Mystics with curse powers.\\nCurses enemies and summons allies."', '"Pháp sư mang sức mạnh nguyền rủa.\\nGây hiệu ứng bất lợi và phản đòn mạnh."'),
        ('"Hand-to-hand combat masters.\\nHighest HP, powerful combos."', '"Bậc thầy cận chiến tay không.\\nHP cực cao, đòn đánh uy lực."'),
        ('"Enter a character name."', '"Vui lòng nhập tên nhân vật."'),
        ('"The name needs at least {MinNameLength} characters."', '"Tên nhân vật cần ít nhất {MinNameLength} ký tự."'),
        ('"The name can have at most {MaxNameLength} characters."', '"Tên nhân vật tối đa {MaxNameLength} ký tự."'),
    ],
    "Client.Main/Controls/UI/SelectCharacter/CharacterCreationDialog.cs": [
        ('"Masters of magical destruction.\\nHigh magic damage, low defense."', '"Bậc thầy phép thuật hủy diệt.\\nSát thương phép cao, phòng thủ thấp."'),
        ('"Warriors of strength and honor.\\nHigh health and physical damage."', '"Chiến binh sức mạnh và danh dự.\\nHP cao, sát thương cận chiến mạnh."'),
        ('"Agile archers and healers.\\nHigh agility, support abilities."', '"Cung thủ nhanh nhẹn và hỗ trợ.\\nTốc độ cao, nhiều kỹ năng buff."'),
        ('"Hybrid warriors with magic.\\nBalanced melee and magic skills."', '"Chiến binh lai giữa kiếm và phép.\\nCân bằng cận chiến và phép thuật."'),
        ('"Commanders with dark powers.\\nSummons pets and commands armies."', '"Thủ lĩnh mang sức mạnh bóng tối.\\nTriệu hồi Chiến Mã và Quạ Tinh."'),
        ('"Mystics with curse powers.\\nCurses enemies and summons."', '"Pháp sư mang sức mạnh nguyền rủa.\\nGây hiệu ứng bất lợi và phản đòn mạnh."'),
        ('"Hand-to-hand combat masters.\\nHighest HP, powerful combos."', '"Bậc thầy cận chiến tay không.\\nHP cực cao, đòn đánh uy lực."'),
        ('"CREATE CHARACTER"', '"TẠO NHÂN VẬT"'),
        ('"Character Name:"', '"Tên nhân vật:"'),
        ('"Enter name (3-10 chars)..."', '"Nhập tên (3-10 ký tự)..."'),
        ('"Select Class:"', '"Chọn chủng tộc:"'),
        ('"CANCEL"', '"HỦY"'),
        ('"Please enter a character name."', '"Vui lòng nhập tên nhân vật."'),
        ('"Character name must be at least 3 characters long."', '"Tên nhân vật phải dài ít nhất 3 ký tự."'),
        ('"Character name must be 10 characters or less."', '"Tên nhân vật tối đa 10 ký tự."'),
    ],
    "Client.Main/Controls/UI/SelectCharacter/CharacterCreationWindow.cs": [
        ('"CREATE CHARACTER"', '"TẠO NHÂN VẬT"'),
        ('"{CharacterClasses.MinNameLength}-{CharacterClasses.MaxNameLength} letters or digits"', '"{CharacterClasses.MinNameLength}-{CharacterClasses.MaxNameLength} chữ cái hoặc số"'),
        ('"Class"', '"Chủng tộc"'),
        ('"Name"', '"Tên nhân vật"'),
        ('"Cancel"', '"Hủy"'),
        ('"CREATE"', '"TẠO"'),
    ],
    "Client.Main/Controls/UI/SelectCharacter/CharacterDeletionDialog.cs": [
        ('"DELETE CHARACTER"', '"XÓA NHÂN VẬT"'),
        ('"Security Code:"', '"Mã bảo mật:"'),
        ('"Enter security code..."', '"Nhập mã bảo mật..."'),
        ('"CANCEL"', '"HỦY"'),
    ],
    "Client.Main/Controls/UI/SelectCharacter/CharacterDeletionWindow.cs": [
        ('"DELETE CHARACTER"', '"XÓA NHÂN VẬT"'),
        ('"This character will be deleted permanently."', '"Nhân vật này sẽ bị xóa vĩnh viễn."'),
        ('"Enter your account security code to confirm."', '"Nhập mã bảo mật tài khoản để xác nhận."'),
        ('"Security code"', '"Mã bảo mật"'),
        ('"Cancel"', '"Hủy"'),
        ('"DELETE"', '"XÓA"'),
    ],
    "Client.Main/Controls/UI/Game/PauseMenu/PauseMenuControl.cs": [
        ('"GAME MENU"', '"MENU GAME"'),
        ('"Resume Game"', '"Tiếp tục chơi"'),
        ('"Settings"', '"Cài đặt"'),
        ('"Character Select"', '"Đổi nhân vật"'),
        ('"Server Select"', '"Đổi máy chủ"'),
        ('"Exit Game"', '"Thoát game"'),
        ('"ESC  -  Resume Game"', '"ESC  -  Tiếp tục chơi"'),
        ('"{state.Name}   -   Level {state.Level}"', '"{state.Name}   -   Cấp {state.Level}"'),
    ],
    "Client.Main/Controls/UI/Game/PauseMenu/Settings/SettingsWindow.cs": [
        ('"SETTINGS"', '"CÀI ĐẶT"'),
        ('"ESC  -  Back"', '"ESC  -  Quay lại"'),
        ('"Hover over an option to see what it does."', '"Chạm vào từng mục để xem mô tả chi tiết."'),
        ('"Back"', '"Quay lại"'),
        ('"Resume Game"', '"Tiếp tục"'),
        ('"Custom"', '"Tùy chỉnh"'),
    ],
    "Client.Main/Controls/UI/Game/PauseMenu/Settings/SettingsCatalog.cs": [
        ('"Display"', '"Hiển thị"'),
        ('"Resolution, window mode and frame rate"', '"Độ phân giải, chế độ màn hình và tốc độ khung hình"'),
        ('"Graphics"', '"Đồ họa"'),
        ('"Overall quality, textures and shadows"', '"Chất lượng hình ảnh, vân bề mặt và đổ bóng"'),
        ('"Lighting"', '"Ánh sáng"'),
        ('"Sun, dynamic lights and material shaders"', '"Ánh nắng, ánh sáng động và hiệu ứng vật liệu"'),
        ('"Audio"', '"Âm thanh"'),
        ('"Music and sound effects"', '"Nhạc nền và hiệu ứng âm thanh"'),
        ('"Interface"', '"Giao diện"'),
        ('"HUD style and on-screen information"', '"Kiểu giao diện và thông tin hiển thị"'),
        ('"Performance"', '"Hiệu năng"'),
        ('"Update rates and low-end hardware options"', '"Tối ưu tốc độ khung hình cho máy cấu hình thấp"'),
        ('"Advanced"', '"Nâng cao"'),
        ('"Developer and debugging views"', '"Tùy chọn kiểm tra hiển thị nâng cao"'),
        ('"Screen"', '"Màn hình"'),
        ('"Resolution"', '"Độ phân giải"'),
        ('"Window Mode"', '"Chế độ cửa sổ"'),
        ('"Windowed"', '"Cửa sổ"'),
        ('"Borderless"', '"Không viền"'),
        ('"Fullscreen"', '"Toàn màn hình"'),
        ('"Render Scale"', '"Tỉ lệ kết xuất 3D"'),
        ('"Frame Rate"', '"Khung hình (FPS)"'),
        ('"Unlimited FPS"', '"Không giới hạn FPS"'),
        ('"Quality"', '"Chất lượng"'),
        ('"Quality Preset"', '"Mức đồ họa"'),
        ('"Auto"', '"Tự động"'),
        ('"Low"', '"Thấp"'),
        ('"Medium"', '"Trung bình"'),
        ('"High"', '"Cao"'),
        ('"Ultra"', '"Siêu cao"'),
        ('"Off"', '"Tắt"'),
        ('"High Quality Textures"', '"Vân bề mặt chất lượng cao"'),
        ('"Remastered Textures"', '"Đồ họa làm mới (Remastered)"'),
        ('"Anti-Aliasing (FXAA)"', '"Khử răng cưa (FXAA)"'),
        ('"Anti-Aliasing (MSAA)"', '"Khử răng cưa (MSAA)"'),
        ('"Grass"', '"Hiển thị cỏ"'),
        ('"Shadows on Grass"', '"Đổ bóng lên cỏ"'),
        ('"Ground Variation"', '"Chi tiết mặt đất"'),
        ('"Weapon Trails"', '"Vệt sáng vũ khí"'),
        ('"Menu Scene Effects"', '"Hiệu ứng màn hình đăng nhập"'),
        ('"World Glow (Bloom)"', '"Hiệu ứng phát sáng (Bloom)"'),
        ('"Map Colour Grading"', '"Tông màu theo bản đồ"'),
        ('"Ambient Occlusion (SSAO)"', '"Đổ bóng góc khuất (SSAO)"'),
        ('"SSAO Strength"', '"Cường độ SSAO"'),
        ('"Height Fog"', '"Sương mù bản đồ"'),
        ('"Character Rim Light"', '"Ánh sáng viền nhân vật"'),
        ('"Shadows"', '"Đổ bóng"'),
        ('"Shadow Quality"', '"Chất lượng bóng"'),
        ('"Shadow Mapping"', '"Đổ bóng thời gian thực"'),
        ('"Monster Mesh Shadows"', '"Đổ bóng chi tiết quái vật"'),
        ('"Sun"', '"Mặt trời"'),
        ('"Sun Light"', '"Ánh sáng mặt trời"'),
        ('"Day-Night Cycle"', '"Chu kỳ Ngày - Đêm"'),
        ('"Sun Direction"', '"Hướng ánh sáng"'),
        ('"West"', '"Tây"'),
        ('"East"', '"Đông"'),
        ('"Sun Strength"', '"Cường độ nắng"'),
        ('"Sun Shadow"', '"Độ tối bóng râm"'),
        ('"Lights & Materials"', '"Ánh sáng & Vật liệu"'),
        ('"Dynamic Lights"', '"Ánh sáng động"'),
        ('"Item Material Shader"', '"Hiệu ứng sáng trang bị"'),
        ('"Monster Material Shader"', '"Hiệu ứng vật liệu quái vật"'),
        ('"Music"', '"Âm nhạc"'),
        ('"Background Music"', '"Nhạc nền bản đồ"'),
        ('"Music Volume"', '"Âm lượng nhạc nền"'),
        ('"Sound Effects"', '"Hiệu ứng âm thanh"'),
        ('"Effects Volume"', '"Âm lượng hiệu ứng"'),
        ('"Layout"', '"Bố cục"'),
        ('"Interface Style"', '"Kiểu giao diện"'),
        ('"Modern"', '"Hiện đại"'),
        ('"Classic"', '"Cổ điển"'),
        ('"Movement & Camera"', '"Di chuyển & Góc nhìn"'),
        ('"Smooth Movement"', '"Di chuyển mượt mà"'),
        ('"Smooth Camera Height"', '"Camera theo địa hình mượt"'),
        ('"Inventory Camera Zoom"', '"Phóng cận cảnh khi mở túi đồ"'),
        ('"Information"', '"Thông tin"'),
        ('"Statistics Panel"', '"Hiển thị bảng FPS"'),
        ('"Update Rates"', '"Tần suất cập nhật"'),
        ('"Animation Update Rate"', '"Tốc độ cập nhật hoạt ảnh"'),
        ('"Light Update Rate"', '"Tốc độ cập nhật ánh sáng"'),
        ('"Hardware"', '"Phần cứng"'),
        ('"Optimize for Integrated GPU"', '"Tối ưu cho GPU tích hợp"'),
        ('"Dynamic Buffer Pool"', '"Tái sử dụng bộ nhớ đệm GPU"'),
        ('"Item Material Animation"', '"Hiệu ứng chuyển động trang bị"'),
        ('"Low Quality Switch"', '"Tự giảm đồ họa khi tụt FPS"'),
        ('"Low Quality on Login Screen"', '"Đồ họa thấp ở màn đăng nhập"'),
        ('"Debug Views"', '"Chế độ kiểm tra"'),
        ('"Bounding Boxes"', '"Khung va chạm vật thể"'),
        ('"Interactive Bounding Boxes"', '"Khung vật thể tương tác"'),
        ('"Lighting Areas"', '"Vùng ảnh hưởng ánh sáng"'),
    ],
    "Client.Main/Controls/UI/Game/Inventory/InventoryControl.cs": [
        ('"Inventory"', '"Túi Đồ"'),
        ('"Shop"', '"Cửa hàng"'),
        ('"Repair"', '"Sửa đồ"'),
        ('"Personal Shop (open)"', '"Cửa hàng cá nhân (đang mở)"'),
        ('"Personal Shop"', '"Cửa hàng cá nhân"'),
        ('"Repair (from level {_repairEnableLevel})"', '"Sửa đồ (từ cấp {_repairEnableLevel})"'),
        ('"Repair mode: ON (L)"', '"Chế độ sửa đồ: BẬT"'),
        ('"Repair mode (L)"', '"Chế độ sửa đồ"'),
        ('"Unknown Item"', '"Vật phẩm lạ"'),
        ('"PET"', '"THÚ"'),
        ('"L.HAND"', '"TAY TRÁI"'),
        ('"GLOVES"', '"GĂNG"'),
        ('"HELM"', '"MŨ"'),
        ('"ARMOR"', '"ÁO"'),
        ('"PANTS"', '"QUẦN"'),
        ('"PEND"', '"DÂY"'),
        ('"RING"', '"NHẪN"'),
        ('"WINGS"', '"CÁNH"'),
        ('"R.HAND"', '"TAY PHẢI"'),
        ('"BOOTS"', '"GIÀY"'),
    ],
    "Client.Main/Controls/UI/Game/MoveCommandWindow.cs": [
        ('"Warp Command Window"', '"Dịch Chuyển Bản Đồ"'),
        ('"Close"', '"Đóng"'),
        ('"Loading map data..."', '"Đang tải danh sách bản đồ..."'),
        ('"MAP"', '"BẢN ĐỒ"'),
        ('"LEVEL"', '"CẤP ĐỘ"'),
        ('"Warp"', '"Dịch chuyển"'),
    ],
    "Client.Main/Controls/UI/Game/Vault/VaultControl.cs": [
        ('"Storage"', '"Rương Đồ"'),
        ('"Deposit"', '"Gửi Zen"'),
        ('"Withdraw"', '"Rút Zen"'),
        ('"VAULT"', '"RƯƠNG ĐỒ"'),
        ('"STORED ITEMS"', '"VẬT PHẨM TRONG RƯƠNG"'),
        ('"Vault"', '"Rương Đồ"'),
        ('"IN"', '"GỬI"'),
        ('"OUT"', '"RÚT"'),
        ('"Unknown Item"', '"Vật phẩm lạ"'),
        ('"Not enough Zen in inventory."', '"Không đủ Zen trong túi đồ."'),
        ('"Not enough Zen in vault."', '"Không đủ Zen trong rương."'),
        ('"Inventory Zen limit reached."', '"Zen trong túi đồ đã đạt giới hạn."'),
    ],
    "Client.Main/Controls/UI/Game/NpcShop/NpcShopControl.cs": [
        ('"Merchant"', '"Cửa Hàng"'),
        ('"Repair item"', '"Sửa món đồ"'),
        ('"Repair all"', '"Sửa tất cả"'),
        ('"Unknown Item"', '"Vật phẩm lạ"'),
    ],
    "Client.Main/Controls/UI/Game/NpcShop/NpcShopControl.Ornate.cs": [
        ('"Repair All"', '"Sửa tất cả"'),
        ('"Repair"', '"Sửa đồ"'),
        ('"Your Zen"', '"Zen hiện có"'),
        ('"Shop"', '"Cửa Hàng"'),
    ],
    "Client.Main/Controls/UI/Game/ChaosMix/ChaosMixControl.cs": [
        ('"CHAOS MIX"', '"MÁY XOAY CHAOS"'),
        ('"PET TRAINER"', '"HUẤN LUYỆN THÚ"'),
        ('"HARMONY REFINERY"', '"TINH LUYỆN ĐÁ TẠO HÓA"'),
        ('"REFINE STONE"', '"ĐÁ TINH LUYỆN"'),
        ('"RESTORE ITEM"', '"KHÔI PHỤC TRANG BỊ"'),
        ('"CHAOS CARD"', '"THẺ CHAOS"'),
        ('"CHERRY BLOSSOM"', '"HOA ANH ĐÀO"'),
        ('"SEED MASTER"', '"CHẾ TẠO NGỌC KHẢM"'),
        ('"SEED RESEARCHER"', '"KHẢM NGỌC SOCKET"'),
        ('"Failure may destroy items."', '"Thất bại có thể làm mất vật phẩm."'),
        ('"MIX BOX"', '"KHUNG KẾT HỢP"'),
        ('"MIXING..."', '"ĐANG KẾT HỢP..."'),
        ('"MIX"', '"KẾT HỢP"'),
        ('"Incorrect mix items."', '"Nguyên liệu kết hợp chưa đúng."'),
        ('"The item has no free socket."', '"Trang bị không còn ô khảm trống."'),
        ('"No seed sphere is mounted on the item."', '"Trang bị chưa gắn ngọc khảm."'),
        ('"Proceed with mix?\\nChance: {chance}%\\nCost: {FormatZen(cost)} Zen{socket}\\n\\nFailure may destroy items."', '"Xác nhận kết hợp?\\nTỉ lệ: {chance}%\\nChi phí: {FormatZen(cost)} Zen{socket}\\n\\nThất bại có thể làm mất vật phẩm."'),
        ('"Mix"', '"Kết hợp"'),
        ('"Cancel"', '"Hủy"'),
        ('"Mix succeeded."', '"Kết hợp thành công!"'),
        ('"Mix failed."', '"Kết hợp thất bại!"'),
        ('"Not enough Zen."', '"Không đủ Zen."'),
        ('"Too many items in mix box."', '"Quá nhiều vật phẩm trong khung."'),
        ('"Character level too low."', '"Cấp độ nhân vật chưa đủ."'),
        ('"Missing required items."', '"Thiếu nguyên liệu yêu cầu."'),
        ('"Invalid item level."', '"Cấp độ trang bị không hợp lệ."'),
        ('"Character class too low."', '"Cấp bậc nhân vật chưa đủ."'),
        ('"Unknown Item"', '"Vật phẩm lạ"'),
        ('"Mix: {FormatMixType(recipe.MixId)}"', '"Công thức: {FormatMixType(recipe.MixId)}"'),
        ('"Chance: {_evaluation.SuccessRate}%"', '"Tỉ lệ thành công: {_evaluation.SuccessRate}%"'),
        ('"Cost: {FormatZen(_evaluation.RequiredZen)} Zen"', '"Chi phí: {FormatZen(_evaluation.RequiredZen)} Zen"'),
        ('"No eligible socket"', '"Không có ô khảm phù hợp"'),
        ('" (click to change)"', '" (chạm để đổi)"'),
        ('"Put items into the mix box."', '"Đặt vật phẩm vào khung kết hợp."'),
        ('"Closest mix: {FormatMixType(similar.MixId)}"', '"Công thức gần giống: {FormatMixType(similar.MixId)}"'),
        ('"Requirements:"', '"Yêu cầu:"'),
        ('"Weapon"', '"Vũ khí"'),
        ('"Armor"', '"Giáp trụ"'),
        ('"Wings (1st)"', '"Cánh Cấp 1"'),
        ('"Wings (2nd)"', '"Cánh Cấp 2"'),
    ],
    "Client.Main/Controls/UI/Game/Trade/TradeControl.cs": [
        ('"TRADE"', '"GIAO DỊCH"'),
        ('"[!] CHECK ITEMS BEFORE ACCEPTING"', '"[!] KIỂM TRA KỸ TRƯỚC KHI ĐỒNG Ý"'),
        ('"CHANGED ({Math.Max(1, GetRemainingSeconds(_myLockEndTime))}s)"', '"ĐÃ ĐỔI ({Math.Max(1, GetRemainingSeconds(_myLockEndTime))}s)"'),
        ('"ACCEPTED"', '"ĐÃ ĐỒNG Ý"'),
        ('"PARTNER ACCEPTED"', '"ĐỐI PHƯƠNG ĐÃ ĐỒNG Ý"'),
        ('"YOU: {_characterState.Name}"', '"BẠN: {_characterState.Name}"'),
        ('"YOUR OFFER LOCKED"', '"ĐÃ KHÓA ĐỒ CỦA BẠN"'),
        ('"PARTNER READY"', '"ĐỐI PHƯƠNG SẴN SÀNG"'),
        ('"LOCKING"', '"ĐANG KHÓA"'),
        ('"PARTNER LOCKING"', '"ĐỐI PHƯƠNG ĐANG KHÓA"'),
        ('"Trade completed successfully!"', '"Giao dịch thành công!"'),
        ('"Trade was cancelled."', '"Giao dịch đã bị hủy."'),
        ('"Trade failed: Inventory is full."', '"Giao dịch thất bại: Túi đồ đã đầy."'),
        ('"Trade timed out."', '"Giao dịch đã hết thời gian."'),
        ('"Trade failed: One or more items cannot be traded."', '"Giao dịch thất bại: Có vật phẩm không thể giao dịch."'),
        ('"Trade ended."', '"Giao dịch đã kết thúc."'),
        ('"Unknown Item"', '"Vật phẩm lạ"'),
    ],
    "Client.Main/Controls/UI/Game/Guild/GuildCreateWindow.cs": [
        ('"The guild name must have 2 to 8 characters."', '"Tên bang hội phải từ 2 đến 8 ký tự."'),
        ('"Paint your guild mark first."', '"Vui lòng vẽ biểu tượng bang hội trước."'),
        ('"CREATE GUILD"', '"TẠO BANG HỘI"'),
        ('"Guild name"', '"Tên bang hội"'),
        ('"Preview"', '"Xem trước"'),
        ('"Waiting for server..."', '"Đang chờ máy chủ..."'),
        ('"Left click: paint   Right click: erase"', '"Chạm/trái: vẽ   Phải: xóa"'),
        ('"CREATE"', '"TẠO"'),
        ('"CANCEL"', '"HỦY"'),
        ('"2-8 letters or digits"', '"2-8 chữ cái hoặc số"'),
    ],
    "Client.Main/Controls/UI/Game/Guild/GuildInfoWindow.cs": [
        ('"GUILD"', '"BANG HỘI"'),
        ('"MEMBERS"', '"THÀNH VIÊN"'),
        ('"UNION"', '"LIÊN MINH"'),
        ('"DISBAND GUILD"', '"GIẢI TÁN BANG"'),
        ('"LEAVE GUILD"', '"RỜI BANG"'),
        ('"APPOINT"', '"BỔ NHIỆM"'),
        ('"DISMISS"', '"BÃI NHIỆM"'),
        ('"KICK"', '"TRỤC XUẤT"'),
        ('"ALLIANCE"', '"LIÊN MINH"'),
        ('"END HOSTILITY"', '"HỦY ĐỐI ĐỊCH"'),
        ('"HOSTILITY"', '"ĐỐI ĐỊCH"'),
        ('"LEAVE"', '"RỜI"'),
        ('"REMOVE"', '"XÓA"'),
        ('"Do you really want to leave {guild}?"', '"Bạn có chắc muốn rời khỏi bang {guild}?"'),
        ('"Do you really want to disband {guild}? All members will be removed."', '"Bạn có chắc muốn giải tán bang {guild}? Toàn bộ thành viên sẽ rời bang."'),
        ('"Remove {member.Name} from the guild?"', '"Trục xuất {member.Name} khỏi bang hội?"'),
        ('"Do you really want to leave the alliance?"', '"Bạn có chắc muốn rời liên minh?"'),
        ('"Remove {guild} from the alliance?"', '"Xóa bang {guild} khỏi liên minh?"'),
        ('"Loading..."', '"Đang tải..."'),
        ('"You are not a member of a guild."', '"Bạn chưa gia nhập bang hội nào."'),
        ('"Talk to the Guild Master NPC to create one,"', '"Gặp NPC Quản Lý Bang để lập bang mới,"'),
        ('"or ask a guild master to accept you."', '"hoặc xin gia nhập một bang hội hiện có."'),
        ('"Guild Master"', '"Chủ Bang"'),
        ('"Members"', '"Thành viên"'),
        ('"{members.Count} ({online} online)"', '"{members.Count} ({online} trực tuyến)"'),
        ('"Score"', '"Điểm"'),
        ('"None"', '"Không có"'),
        ('"Rival guild"', '"Bang đối địch"'),
        ('"Alliance"', '"Liên minh"'),
        ('"Name"', '"Tên"'),
        ('"Position"', '"Chức vụ"'),
        ('"Server"', '"Máy chủ"'),
        ('"Loading member list..."', '"Đang tải danh sách thành viên..."'),
        ('"Offline"', '"Ngoại tuyến"'),
        ('"Alliance: {guild!.AllianceName}"', '"Liên minh: {guild!.AllianceName}"'),
        ('"Your guild is not part of an alliance."', '"Bang của bạn chưa tham gia liên minh."'),
        ('"Guild masters nearby"', '"Chủ bang ở gần"'),
        ('"Guild"', '"Bang hội"'),
        ('"Stand near another guild master to send a request."', '"Đứng gần Chủ bang khác để gửi lời mời."'),
    ],
    "Client.Main/Controls/UI/Game/Friends/FriendListWindow.cs": [
        ('"FRIENDS"', '"BẠN BÈ"'),
        ('"LETTERS"', '"THƯ TÍN"'),
        ('"Letters {_friends.GetLetters().Count} / {_friends.MaxLetters}"', '"Thư {_friends.GetLetters().Count} / {_friends.MaxLetters}"'),
        ('"{CountOnline()} / {_friends.GetFriends().Count} online"', '"{CountOnline()} / {_friends.GetFriends().Count} trực tuyến"'),
        ('"CHAT"', '"NHẮN TIN"'),
        ('"LETTER"', '"GỬI THƯ"'),
        ('"DELETE"', '"XÓA"'),
        ('"READ"', '"ĐỌC"'),
        ('"WRITE"', '"VIẾT THƯ"'),
        ('"{name} is already on your friend list."', '"{name} đã có trong danh sách bạn bè."'),
        ('"Remove {friend.Name} from your friend list?"', '"Xóa {friend.Name} khỏi danh sách bạn bè?"'),
        ('"ONLINE"', '"TRỰC TUYẾN"'),
        ('"OFFLINE"', '"NGOẠI TUYẾN"'),
        ('"ADD"', '"THÊM"'),
        ('"Name"', '"Tên"'),
        ('"Server"', '"Máy chủ"'),
        ('"Your friend list is empty."', '"Danh sách bạn bè trống."'),
        ('"Loading..."', '"Đang tải..."'),
        ('"Server {friend.ServerId + 1}"', '"Máy chủ {friend.ServerId + 1}"'),
        ('"Offline"', '"Ngoại tuyến"'),
        ('"From"', '"Từ"'),
        ('"Subject"', '"Tiêu đề"'),
        ('"Your letter box is empty."', '"Hộp thư của bạn đang trống."'),
        ('"Character name to add"', '"Nhập tên nhân vật cần kết bạn"'),
    ],
    "Client.Main/Controls/UI/Game/Friends/ChatRoomWindow.cs": [
        ('"Connecting to the chat with {session.FriendName}..."', '"Đang kết nối trò chuyện với {session.FriendName}..."'),
        ('"CHAT"', '"TRÒ CHUYỆN"'),
        ('"The message could not be sent."', '"Không thể gửi tin nhắn."'),
        ('"{name} has been invited."', '"Đã mời {name}."'),
        ('"{name} could not be invited."', '"Không thể mời {name}."'),
        ('"Inviting {name}..."', '"Đang mời {name}..."'),
        ('"{name} joined the chat."', '"{name} đã tham gia phòng chat."'),
        ('"{name} left the chat."', '"{name} đã rời phòng chat."'),
        ('"The chat connection was closed."', '"Kết nối trò chuyện đã đóng."'),
        ('"SEND"', '"GỬI"'),
        ('"INVITE"', '"MỜI"'),
        ('"No other friend online"', '"Không có bạn nào khác trực tuyến"'),
        ('"Type a message and press Enter"', '"Nhập tin nhắn rồi nhấn Gửi"'),
    ],
    "Client.Main/Controls/UI/Game/Friends/LetterComposeWindow.cs": [
        ('"WRITE LETTER"', '"VIẾT THƯ"'),
        ('"The letter was not sent."', '"Không thể gửi thư."'),
        ('"Enter the receiver."', '"Nhập tên người nhận."'),
        ('"Enter a subject."', '"Nhập tiêu đề thư."'),
        ('"Write a message."', '"Nhập nội dung thư."'),
        ('"To"', '"Đến"'),
        ('"Subject"', '"Tiêu đề"'),
        ('"Sending..."', '"Đang gửi..."'),
        ('"SEND"', '"GỬI"'),
        ('"CANCEL"', '"HỦY"'),
        ('"Character name"', '"Tên nhân vật"'),
        ('"Write your message here (Enter = new line, arrows move the cursor)"', '"Nhập nội dung thư tại đây..."'),
    ],
    "Client.Main/Controls/UI/Game/Friends/LetterReadWindow.cs": [
        ('"LETTER"', '"ĐỌC THƯ"'),
        ('"From"', '"Người gửi"'),
        ('"Date"', '"Ngày"'),
        ('"Loading letter..."', '"Đang tải thư..."'),
        ('"REPLY"', '"TRẢ LỜI"'),
        ('"DELETE"', '"XÓA"'),
        ('"CLOSE"', '"ĐÓNG"'),
    ],
    "Client.Main/Controls/UI/Game/PlayerContextMenu.cs": [
        ('"Party Invite"', '"Mời Tổ Đội"'),
        ('"Trade Request"', '"Giao Dịch"'),
        ('"Duel Request"', '"Thách Đấu"'),
        ('"View Store"', '"Xem Cửa Hàng"'),
        ('"Whisper"', '"Nhắn Riêng"'),
        ('"Add Friend"', '"Kết Bạn"'),
        ('"Join Guild"', '"Xin Vào Bang"'),
    ],
    "Client.Main/Controls/UI/Game/Hud/Classic/PotionImprintControl.cs": [
        ('"Potion Available"', '"Bình hồi phục hiện có"'),
        ('"Potion Imprint"', '"Gắn Bình Hồi Phục"'),
        ('"Save"', '"Lưu"'),
        ('"Cancel"', '"Hủy"'),
        ('"Description"', '"Mô tả"'),
        ('"Descrição"', '"Mô tả"'),
        ('"{name}\\nIn inventory: {invCount}"', '"{name}\\nTrong túi đồ: {invCount}"'),
    ],
    "Client.Main/Controls/UI/Game/Hud/Classic/SkillImprintControl.cs": [
        ('"Set 1"', '"Bộ 1"'),
        ('"Set 2"', '"Bộ 2"'),
        ('"Skill Info"', '"Thông Tin Kỹ Năng"'),
        ('"Description"', '"Mô tả"'),
        ('"Basic Skill"', '"Kỹ Năng Cơ Bản"'),
        ('"Special Skill"', '"Kỹ Năng Đặc Biệt"'),
        ('"Skill Imprint"', '"Gắn Kỹ Năng"'),
        ('"Save"', '"Lưu"'),
        ('"Cancel"', '"Hủy"'),
        ('"Temporarily increases your defense."', '"Tạm thời tăng sức phòng thủ."'),
        ('"Stuns the target, preventing it from moving for a short time."', '"Làm choáng mục tiêu trong thời gian ngắn."'),
        ('"Removes the stun effect."', '"Giải hiệu ứng choáng."'),
        ('"Temporarily increases the mana of you and your party members."', '"Tăng Mana cho bản thân và tổ đội."'),
        ('"Turns you invisible to monsters for a short time."', '"Tàng hình trước quái vật trong thời gian ngắn."'),
        ('"Removes the invisibility effect."', '"Xóa hiệu ứng tàng hình."'),
        ('"Party buff that grants a protective shield."', '"Tạo khiên bảo vệ cho toàn tổ đội."'),
        ('"Restricts the target\'s movement."', '"Khóa chân mục tiêu."'),
        ('"Reveals and pursues the target."', '"Phát hiện và truy đuổi mục tiêu."'),
        ('"Burns the target\'s shield with holy fire."', '"Đốt cháy khiên đối phương bằng lửa thánh."'),
    ],
    "Client.Main/Controls/UI/Game/Hud/Classic/MasteryLayout.cs": [
        ('"Common Skills"', '"Kỹ Năng Chung"'),
        ('"Specialty I"', '"Nhánh I"'),
        ('"Specialty II"', '"Nhánh II"'),
    ],
    "Client.Main/Controls/UI/Game/Hud/Classic/MasteryTreeControl.cs": [
        ('"No master points available."', '"Bạn chưa có điểm Master."'),
        ('"This skill is already at maximum level."', '"Kỹ năng này đã đạt cấp tối đa."'),
        ('"Level: {_state.MasterLevel}"', '"Cấp Master: {_state.MasterLevel}"'),
        ('"Points: {_state.MasterLevelUpPoints}"', '"Điểm Master: {_state.MasterLevelUpPoints}"'),
        ('"Level: {level} / {node.Entry.MaxLevel}"', '"Cấp: {level} / {node.Entry.MaxLevel}"'),
        ('"Requires: {reqName} Lv.10"', '"Yêu cầu: {reqName} Cấp 10"'),
        ('"Click to learn (+1)"', '"Chạm để học (+1)"'),
    ],
    "Client.Main/Controls/UI/Game/Hud/DevilSquareCountdownControl.cs": [
        ('"You will enter Devil Square (in {0} seconds)."', '"Bạn sẽ vào Quảng Trường Quỷ sau {0} giây."'),
        ('"The gate of Devil Square will close down in {0} seconds."', '"Cổng Quảng Trường Quỷ đóng sau {0} giây."'),
        ('"The gate of Devil Square is closing down ({0} seconds remaining)."', '"Cổng Quảng Trường Quỷ sắp đóng (còn {0} giây)."'),
        ('"Hurry!"', '"Nhanh lên!"'),
    ],
    "Client.Main/Controls/UI/Game/BloodCastleEnterControl.cs": [
        ('"Enter with an Invisibility Cloak ticket matching your gate level."', '"Cần Áo Choàng Tàng Hình (Vé BC) đúng cấp cổng."'),
        ('"Only the highlighted gate matches your level."', '"Chỉ cổng được đánh dấu mới phù hợp cấp độ của bạn."'),
        ('"Each gate corresponds to a specific level range."', '"Mỗi cổng tương ứng với một khoảng cấp độ."'),
        ('"Special classes (Dark Lord, Dark, Rage Fighter) have different level requirements."', '"Các lớp đặc biệt (MG, DL, RF) có mốc cấp độ riêng."'),
        ('"BLOOD CASTLE"', '"HUYẾT LÂU (BLOOD CASTLE)"'),
        ('"ENTER"', '"VÀO CỔNG"'),
        ('"TICKET"', '"VÉ VÀO"'),
        ('"Active Gate: Blood Castle {_activeIndex + 1}"', '"Cổng phù hợp: Huyết Lâu {_activeIndex + 1}"'),
        ('"Ticket OK: Blood Castle {_expectedTicketLevel}"', '"Vé hợp lệ: Huyết Lâu {_expectedTicketLevel}"'),
        ('"Ticket mismatch: need BC{_expectedTicketLevel}, have BC{_foundTicketLevel}"', '"Sai cấp vé: cần BC{_expectedTicketLevel}, đang có BC{_foundTicketLevel}"'),
        ('"Invisibility Cloak required to enter."', '"Cần có Áo Choàng Tàng Hình (Vé BC) để vào."'),
        ('"Master Level"', '"Cấp Master"'),
    ],
    "Client.Main/Controls/UI/Game/BloodCastleResultControl.cs": [
        ('"BLOOD CASTLE RESULT"', '"KẾT QUẢ HUYẾT LÂU"'),
        ('"Mission Complete!"', '"Hoàn Thành Nhiệm Vụ!"'),
        ('"Mission Failed!"', '"Nhiệm Vụ Thất Bại!"'),
        ('"You have successfully protected the Saint."', '"Bạn đã bảo vệ thành công Thiên Sứ."'),
        ('"The Saint has been slain."', '"Thiên Sứ đã bị hạ gục."'),
        ('"Experience Gained: {_experience:N0}"', '"Kinh nghiệm nhận được: {_experience:N0}"'),
        ('"Zen Gained: {_zen:N0}"', '"Zen nhận được: {_zen:N0}"'),
        ('"Score: {_score:N0}"', '"Điểm số: {_score:N0}"'),
    ],
    "Client.Main/Controls/UI/Game/BloodCastleTimeControl.cs": [
        ('"Remaining: {_killedMonsters}"', '"Còn lại: {_killedMonsters}"'),
        ('"Remaining Time"', '"Thời gian còn lại"'),
    ],
    "Client.Main/Controls/UI/Game/DevilSquareEnterControl.cs": [
        ('"Enter with a Devil\'s Invitation ticket."', '"Cần Vé Quảng Trường Quỷ (DS) đúng cấp."'),
        ('"Only the highlighted gate matches your level."', '"Chỉ cổng được đánh dấu mới phù hợp cấp độ của bạn."'),
        ('"Each gate corresponds to a specific level range."', '"Mỗi cổng tương ứng với một khoảng cấp độ."'),
        ('"Entrance closes shortly before the event starts."', '"Cổng sẽ đóng ngay trước khi sự kiện bắt đầu."'),
        ('"DEVIL SQUARE"', '"QUẢNG TRƯỜNG QUỶ"'),
        ('"ENTER"', '"VÀO CỔNG"'),
        ('"INVITATION"', '"VÉ MỜI"'),
        ('"Active Gate: Devil Square {_activeIndex + 1}"', '"Cổng phù hợp: Quảng Trường Quỷ {_activeIndex + 1}"'),
        ('"Invitation OK: Devil\'s Invitation +{_expectedInvitationLevel}"', '"Vé hợp lệ: Vé Quảng Trường Quỷ +{_expectedInvitationLevel}"'),
        ('"Invitation mismatch: need +{_expectedInvitationLevel}, have +{_foundInvitationLevel}"', '"Sai cấp vé: cần +{_expectedInvitationLevel}, đang có +{_foundInvitationLevel}"'),
        ('"Devil\'s Invitation required to enter."', '"Cần có Vé Quảng Trường Quỷ để tham gia."'),
        ('"Master Level"', '"Cấp Master"'),
    ],
    "Client.Main/Controls/UI/Game/EventZoneHudControl.cs": [
        ('"Selupan defeated"', '"Đã hạ gục Selupan"'),
        ('"Battle failed"', '"Trận chiến thất bại"'),
        ('"KANTURU CLEARED"', '"HOÀN THÀNH KANTURU"'),
        ('"KANTURU FAILED"', '"THẤT BẠI KANTURU"'),
        ('"Time: {FormatTime(KanturuEventState.TimeLeft)}"', '"Thời gian: {FormatTime(KanturuEventState.TimeLeft)}"'),
        ('"Monsters: {KanturuEventState.Monsters}"', '"Quái vật: {KanturuEventState.Monsters}"'),
        ('"Players: {KanturuEventState.Users}"', '"Người chơi: {KanturuEventState.Users}"'),
        ('"CRYWOLF FORTRESS"', '"PHÁO ĐÀI SÓI (CRYWOLF)"'),
        ('"The fortress was defended"', '"Bảo vệ thành công Pháo Đài Sói"'),
        ('"The fortress was occupied"', '"Pháo Đài Sói đã bị chiếm"'),
        ('"Contract the altars!"', '"Hãy giữ chặt các Bệ Thờ!"'),
        ('"Defend the statue!"', '"Bảo vệ Tượng Sói!"'),
        ('"Time: {FormatTime(CrywolfEventState.TimeLeft)}"', '"Thời gian: {FormatTime(CrywolfEventState.TimeLeft)}"'),
        ('"Statue shield: {CrywolfEventState.ShieldPercent}%"', '"Khiên Tượng Sói: {CrywolfEventState.ShieldPercent}%"'),
    ],
    "Client.Main/Controls/UI/Game/InstancedEventHud.cs": [
        ('"Monsters passed: {_goalCount} / {_goalMax}"', '"Quái vượt qua: {_goalCount} / {_goalMax}"'),
        ('"Defend the magic circle"', '"Bảo vệ vòng tròn ma pháp"'),
        ('"Monsters: {_monsterCount}"', '"Quái vật: {_monsterCount}"'),
        ('"Loot time"', '"Thời gian nhặt đồ"'),
        ('"Monsters appear in"', '"Quái xuất hiện sau"'),
        ('"Time attack"', '"Thời gian chiến đấu"'),
    ],
    "Client.Main/Controls/UI/Game/InstancedEventResultWindow.cs": [
        ('"EVENT RESULT"', '"KẾT QUẢ SỰ KIỆN"'),
        ('"Name"', '"Tên"'),
        ('"CLOSE"', '"ĐÓNG"'),
    ],
    "Client.Main/Controls/UI/Game/Hud/GuildWarHudControl.cs": [
        ('"Your guild"', '"Bang của bạn"'),
        ('"GUILD WAR"', '"BANG CHIẾN"'),
    ],
}

ui_files_patched = 0
ui_strings_patched = 0
for rel_path, pairs in ui_translations.items():
    if not os.path.exists(rel_path):
        print(f"[v3.5][WARN] File not found, skipping: {rel_path}")
        continue
    with open(rel_path, "r", encoding="utf-8") as f:
        text = f.read()
    changed = 0
    for old, new in pairs:
        if old in text:
            text = text.replace(old, new)
            changed += 1
    if changed > 0:
        with open(rel_path, "w", encoding="utf-8") as f:
            f.write(text)
        ui_files_patched += 1
        ui_strings_patched += changed

print(f"[v3.5] Localized {ui_strings_patched} UI strings across {ui_files_patched} client UI files.")

# ------------------------------------------------------------------
# 13. MU Phuong Hoang v3.6 — Direct Potion Drop + Mobile Map Warp + ACTIVATE Big Touch Chat!
# ------------------------------------------------------------------

# 13a. CRITICAL FIX: ChatUiTheme.UseModernLayout was hardcoded TRUE, which bypassed our big mobile chat!
with open("Client.Main/Controls/UI/Game/Chat/ChatUiTheme.cs", "r", encoding="utf-8") as f:
    ct_src = f.read()
assert "UseModernLayout = true;" in ct_src, "ChatUiTheme.UseModernLayout = true not found"
ct_src = ct_src.replace("UseModernLayout = true;", "UseModernLayout = false;", 1)
with open("Client.Main/Controls/UI/Game/Chat/ChatUiTheme.cs", "w", encoding="utf-8") as f:
    f.write(ct_src)

# Upgrade Mobile Chat bar size to 680x116 (super comfortable on phone touchscreens!)
with open("Client.Main/Controls/UI/Game/Chat/ChatInputBoxControl.cs", "r", encoding="utf-8") as f:
    ci_src = f.read()
ci_src = ci_src.replace("? new Point(640, 106)", "? new Point(Math.Min(680, Math.Max(520, UiScaler.VirtualSize.X - 24)), 116)", 1)
ci_src = ci_src.replace("private Rectangle MobileChatCloseRect => new(DisplayRectangle.Right - 54, DisplayRectangle.Y + 8, 44, 34);",
                        "private Rectangle MobileChatCloseRect => new(DisplayRectangle.Right - 58, DisplayRectangle.Y + 8, 48, 38);", 1)
ci_src = ci_src.replace("private Rectangle MobileChatSendRect  => new(DisplayRectangle.Right - 106, DisplayRectangle.Y + 50, 96, 44);",
                        "private Rectangle MobileChatSendRect  => new(DisplayRectangle.Right - 118, DisplayRectangle.Y + 54, 108, 52);", 1)
ci_src = ci_src.replace("private Rectangle MobileChatInputRect => new(DisplayRectangle.X + 10, DisplayRectangle.Y + 50, DisplayRectangle.Width - 124, 44);",
                        "private Rectangle MobileChatInputRect => new(DisplayRectangle.X + 10, DisplayRectangle.Y + 54, DisplayRectangle.Width - 136, 52);", 1)
ci_src = ci_src.replace("int buttonWidth = 78;\n            int buttonHeight = 34;", "int buttonWidth = 86;\n            int buttonHeight = 38;", 1)
ci_src = ci_src.replace("_chatInput.Y = 50;\n            _chatInput.ViewSize = new Point(size.X - 124, 44);",
                        "_chatInput.Y = 54;\n            _chatInput.ViewSize = new Point(size.X - 136, 52);", 1)
ci_src = ci_src.replace("Y = 52;", "Y = 46;")
with open("Client.Main/Controls/UI/Game/Chat/ChatInputBoxControl.cs", "w", encoding="utf-8") as f:
    f.write(ci_src)
print("[v3.6] Activated Big Mobile Touch Chat (680x116) via ChatUiTheme.UseModernLayout = false.")

# 13b. InventoryControl.cs: Add ReturnPickedItemToBag() + direct drag-drop onto BottomBar potion squares
with open("Client.Main/Controls/UI/Game/Inventory/InventoryControl.cs", "r", encoding="utf-8") as f:
    inv_src = f.read()

old_drop_call = """                if (!IsMouseOverGrid() && _itemDragMoved)
                {
                    HandleDropOutsideInventory();
                }"""
new_drop_call = """                if (!IsMouseOverGrid() && _itemDragMoved)
                {
                    if (Scene is Client.Main.Scenes.GameScene gsBar && gsBar.ClassicBottomBar != null &&
                        gsBar.ClassicBottomBar.TryAssignDraggedItemAt(_pickedItemRenderer.Item, MuGame.Instance.UiMouseState.Position))
                    {
                        ReturnPickedItemToBag();
                        return;
                    }
                    HandleDropOutsideInventory();
                }"""
assert old_drop_call in inv_src, "InventoryControl HandleDropOutsideInventory hook not found"
inv_src = inv_src.replace(old_drop_call, new_drop_call, 1)

old_get_drag = "        public InventoryItem GetDraggedItem() => _pickedItemRenderer.Item;"
new_get_drag = """        public InventoryItem GetDraggedItem() => _pickedItemRenderer.Item;

        public void ReturnPickedItemToBag()
        {
            if (_pickedItemRenderer.Item != null)
            {
                InventoryItem itemToReturn = _pickedItemRenderer.Item;
                AddItem(itemToReturn);
                ReleasePickedItem();
            }
        }"""
assert old_get_drag in inv_src, "InventoryControl GetDraggedItem not found"
inv_src = inv_src.replace(old_get_drag, new_get_drag, 1)

with open("Client.Main/Controls/UI/Game/Inventory/InventoryControl.cs", "w", encoding="utf-8") as f:
    f.write(inv_src)
print("[v3.6] Hooked InventoryControl drag-drop directly into BottomBar 3 potion slots.")

# 13c. MoveCommandWindow: Centered, Touch-Scrollable 480x540 Mobile Map Warp Menu!
mobile_map_cs = r'''using System;
using Client.Main.Controllers;
using Client.Main.Core.Client;
using Client.Main.Data;
using Client.Main.Graphics;
using Client.Main.Helpers;
using Client.Main.Models;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using Microsoft.Xna.Framework.Input;
using Microsoft.Xna.Framework.Input.Touch;

namespace Client.Main.Controls.UI.Game
{
    public partial class MoveCommandWindow
    {
        private const int MobileMapW = 480;
        private const int MobileMapH = 540;
        private const int MobileMapHeaderH = 44;
        private const int MobileMapColHeaderH = 26;
        private const int MobileMapRowH = 40;
        private const int MobileMapVisibleRows = 9; // 9 * 40 = 360px
        private const int MobileMapFooterH = 52;

        private bool _mobileMapTouchDown;
        private int _mobileMapTouchStartY;
        private int _mobileMapTouchStartScroll;
        private bool _mobileMapDragged;
        private int _mobileMapPressedId = -1; // 0 = close, 1 = pageUp, 2 = pageDown, 100+i = row i
        private int _mobileMapPrevWheel;

        private Rectangle _mmCloseRect;
        private Rectangle _mmListRect;
        private Rectangle _mmPrevBtnRect;
        private Rectangle _mmNextBtnRect;
        private readonly Rectangle[] _mmRowRects = new Rectangle[MobileMapVisibleRows];

        private void CenterMobileMapWindow()
        {
            Scale = 1f;
            Align = ControlAlign.None;
            ControlSize = new Point(MobileMapW, MobileMapH);
            ViewSize = ControlSize;

            int vw = Math.Max(MobileMapW + 16, UiScaler.VirtualSize.X);
            int vh = Math.Max(MobileMapH + 116, UiScaler.VirtualSize.Y);
            X = (vw - MobileMapW) / 2;

            int availTop = 44;
            int availBottom = vh - 76;
            int centeredY = availTop + (availBottom - availTop - MobileMapH) / 2;
            Y = Math.Clamp(centeredY, availTop, Math.Max(availTop, availBottom - MobileMapH));
        }

        private void ComputeMobileMapRects()
        {
            int ox = DisplayRectangle.X;
            int oy = DisplayRectangle.Y;

            _mmCloseRect = new Rectangle(ox + MobileMapW - 48, oy + 6, 40, 32);

            int listY = oy + MobileMapHeaderH + MobileMapColHeaderH + 4;
            _mmListRect = new Rectangle(ox + 14, listY, MobileMapW - 28, MobileMapVisibleRows * MobileMapRowH);
            for (int i = 0; i < MobileMapVisibleRows; i++)
                _mmRowRects[i] = new Rectangle(_mmListRect.X, _mmListRect.Y + i * MobileMapRowH, _mmListRect.Width, MobileMapRowH - 4);

            int footY = oy + MobileMapH - MobileMapFooterH + 8;
            _mmPrevBtnRect = new Rectangle(ox + 14, footY, 108, 36);
            _mmNextBtnRect = new Rectangle(ox + MobileMapW - 14 - 108, footY, 108, 36);
        }

        private void UpdateMobileClassicMap(CharacterState state)
        {
            if (Scale != 1f || ControlSize.X != MobileMapW || ControlSize.Y != MobileMapH)
                CenterMobileMapWindow();

            if (_currentlyDisplayableMaps == null || _currentlyDisplayableMaps.Count == 0)
                LoadMapData();

            if (_currentlyDisplayableMaps != null)
            {
                for (int i = 0; i < _currentlyDisplayableMaps.Count; i++)
                {
                    var m = _currentlyDisplayableMaps[i];
                    m.CanMove = CanPlayerMoveTo(m, state);
                    _currentlyDisplayableMaps[i] = m;
                }
            }

            int total = _currentlyDisplayableMaps?.Count ?? 0;
            int maxScroll = Math.Max(0, total - MobileMapVisibleRows);
            _currentScrollOffset = Math.Clamp(_currentScrollOffset, 0, maxScroll);
            ComputeMobileMapRects();

            var panelRect = new Rectangle(DisplayRectangle.X, DisplayRectangle.Y, MobileMapW, MobileMapH);

            // Mouse wheel support
            var mouse = MuGame.Instance.UiMouseState;
            var prevMouse = MuGame.Instance.PrevUiMouseState;
            if (panelRect.Contains(mouse.Position) && mouse.ScrollWheelValue != _mobileMapPrevWheel)
            {
                int delta = mouse.ScrollWheelValue - _mobileMapPrevWheel;
                if (delta != 0)
                    _currentScrollOffset = Math.Clamp(_currentScrollOffset + (delta > 0 ? -2 : 2), 0, maxScroll);
            }
            _mobileMapPrevWheel = mouse.ScrollWheelValue;

            // Touch (with smooth vertical swipe-scroll!) + Mouse fallback
            var touches = MuGame.Instance.Touch;
            if (touches.Count > 0)
            {
                bool handledAny = false;
                for (int i = 0; i < touches.Count; i++)
                {
                    var t = touches[i];
                    var vp = UiScaler.ToVirtual(t.Position);
                    var pt = new Point((int)vp.X, (int)vp.Y);

                    if (t.State == TouchLocationState.Pressed && panelRect.Contains(pt))
                    {
                        _mobileMapTouchDown = true;
                        _mobileMapTouchStartY = pt.Y;
                        _mobileMapTouchStartScroll = _currentScrollOffset;
                        _mobileMapDragged = false;
                        _mobileMapPressedId = HitTestMobileMap(pt);
                        Scene?.SetMouseInputConsumed();
                        handledAny = true;
                        break;
                    }
                    else if (t.State == TouchLocationState.Moved && _mobileMapTouchDown)
                    {
                        Scene?.SetMouseInputConsumed();
                        int dy = _mobileMapTouchStartY - pt.Y;
                        if (Math.Abs(dy) > 14)
                        {
                            _mobileMapDragged = true;
                            _mobileMapPressedId = -1;
                            int rowDelta = dy / MobileMapRowH;
                            _currentScrollOffset = Math.Clamp(_mobileMapTouchStartScroll + rowDelta, 0, maxScroll);
                        }
                        handledAny = true;
                        break;
                    }
                    else if (t.State == TouchLocationState.Released && _mobileMapTouchDown)
                    {
                        Scene?.SetMouseInputConsumed();
                        if (!_mobileMapDragged)
                        {
                            int hit = HitTestMobileMap(pt);
                            if (hit >= 0) ExecuteMobileMapAction(hit, maxScroll);
                        }
                        _mobileMapTouchDown = false;
                        _mobileMapDragged = false;
                        _mobileMapPressedId = -1;
                        handledAny = true;
                        break;
                    }
                }
                if (!handledAny)
                {
                    _mobileMapTouchDown = false;
                    _mobileMapPressedId = -1;
                }
                return;
            }

            // Mouse click fallback (desktop / emulator)
            _mobileMapTouchDown = false;
            _mobileMapPressedId = -1;
            if (!panelRect.Contains(mouse.Position))
                return;

            bool isDown = mouse.LeftButton == ButtonState.Pressed;
            bool justPressed = isDown && prevMouse.LeftButton == ButtonState.Released;
            if (isDown)
            {
                Scene?.SetMouseInputConsumed();
                int hit = HitTestMobileMap(mouse.Position);
                _mobileMapPressedId = hit;
                if (justPressed && hit >= 0)
                    ExecuteMobileMapAction(hit, maxScroll);
            }
        }

        private int HitTestMobileMap(Point pt)
        {
            if (_mmCloseRect.Contains(pt)) return 0;
            if (_mmPrevBtnRect.Contains(pt)) return 1;
            if (_mmNextBtnRect.Contains(pt)) return 2;
            int total = _currentlyDisplayableMaps?.Count ?? 0;
            int visible = Math.Min(MobileMapVisibleRows, Math.Max(0, total - _currentScrollOffset));
            for (int i = 0; i < visible; i++)
            {
                if (_mmRowRects[i].Contains(pt)) return 100 + i;
            }
            return -1;
        }

        private void ExecuteMobileMapAction(int hit, int maxScroll)
        {
            if (hit == 0)
            {
                SoundController.Instance?.PlayBuffer("Sound/iButtonClick.wav");
                ToggleVisibility();
            }
            else if (hit == 1)
            {
                SoundController.Instance?.PlayBuffer("Sound/iButtonClick.wav");
                _currentScrollOffset = Math.Clamp(_currentScrollOffset - MobileMapVisibleRows, 0, maxScroll);
            }
            else if (hit == 2)
            {
                SoundController.Instance?.PlayBuffer("Sound/iButtonClick.wav");
                _currentScrollOffset = Math.Clamp(_currentScrollOffset + MobileMapVisibleRows, 0, maxScroll);
            }
            else if (hit >= 100)
            {
                int visualIdx = hit - 100;
                int actualIdx = _currentScrollOffset + visualIdx;
                if (_currentlyDisplayableMaps != null && actualIdx >= 0 && actualIdx < _currentlyDisplayableMaps.Count)
                {
                    var mapInfo = _currentlyDisplayableMaps[actualIdx];
                    if (mapInfo.CanMove)
                    {
                        SoundController.Instance?.PlayBuffer("Sound/iButtonClick.wav");
                        MapWarpRequested?.Invoke(mapInfo.Index, mapInfo.DisplayName);
                        Visible = false;
                        if (Scene?.FocusControl == this) Scene.FocusControl = null;
                    }
                    else
                    {
                        SoundController.Instance?.PlayBuffer("Sound/iButtonClick.wav");
                    }
                }
            }
        }

        private void DrawMobileClassicMap()
        {
            var sb = GraphicsManager.Instance?.Sprite;
            var pixel = GraphicsManager.Instance?.Pixel;
            var font = GraphicsManager.Instance?.Font;
            if (sb == null || pixel == null || font == null)
                return;

            if (Scale != 1f || ControlSize.X != MobileMapW || ControlSize.Y != MobileMapH)
                CenterMobileMapWindow();
            ComputeMobileMapRects();

            var state = _networkManager?.GetCharacterState();
            int ox = DisplayRectangle.X;
            int oy = DisplayRectangle.Y;
            float a = Alpha;

            SpriteBatchScope? scope = null;
            if (!SpriteBatchScope.BatchIsBegun)
            {
                scope = new SpriteBatchScope(sb, SpriteSortMode.Deferred, BlendState.AlphaBlend,
                    SamplerState.LinearClamp, DepthStencilState.None, null, null, UiScaler.SpriteTransform);
            }

            try
            {
                // Outer frame
                var panel = new Rectangle(ox, oy, MobileMapW, MobileMapH);
                sb.Draw(pixel, new Rectangle(ox - 2, oy - 2, MobileMapW + 4, MobileMapH + 4), Color.Black * (0.6f * a));
                DrawMapBox(sb, pixel, panel, new Color(15, 14, 20) * (0.97f * a), new Color(176, 138, 74) * a);

                // Title bar
                var titleBar = new Rectangle(ox + 2, oy + 2, MobileMapW - 4, MobileMapHeaderH - 2);
                sb.Draw(pixel, titleBar, new Color(34, 24, 18) * a);
                sb.Draw(pixel, new Rectangle(titleBar.X, titleBar.Y, titleBar.Width, 2), new Color(224, 178, 86) * a);
                sb.Draw(pixel, new Rectangle(titleBar.X, titleBar.Bottom - 1, titleBar.Width, 1), new Color(150, 118, 62) * a);
                DrawMapTextLeft(sb, font, "DỊCH CHUYỂN BẢN ĐỒ", new Rectangle(ox + 16, oy + 4, MobileMapW - 80, MobileMapHeaderH - 6), 0.74f, new Color(255, 224, 136) * a);

                // Close X button
                DrawMapBox(sb, pixel, _mmCloseRect, (_mobileMapPressedId == 0 ? new Color(172, 42, 42) : new Color(138, 32, 32)) * a, new Color(240, 152, 130) * a);
                DrawMapTextCenter(sb, font, "X", _mmCloseRect, 0.72f, Color.White * a);

                // Column headers
                int colY = oy + MobileMapHeaderH + 4;
                DrawMapTextLeft(sb, font, "BẢN ĐỒ", new Rectangle(ox + 24, colY, 210, MobileMapColHeaderH), 0.56f, new Color(214, 186, 120) * a);
                DrawMapTextRight(sb, font, "CẤP ĐỘ", new Rectangle(ox + 240, colY, 96, MobileMapColHeaderH), 0.56f, new Color(214, 186, 120) * a);
                DrawMapTextRight(sb, font, "ZEN", new Rectangle(ox + 344, colY, 110, MobileMapColHeaderH), 0.56f, new Color(214, 186, 120) * a);

                // Map rows
                int total = _currentlyDisplayableMaps?.Count ?? 0;
                int visible = Math.Min(MobileMapVisibleRows, Math.Max(0, total - _currentScrollOffset));
                if (total == 0)
                {
                    DrawMapTextCenter(sb, font, "Đang tải danh sách bản đồ...", _mmListRect, 0.66f, new Color(185, 180, 170) * a);
                }
                else
                {
                    for (int i = 0; i < visible; i++)
                    {
                        var map = _currentlyDisplayableMaps[_currentScrollOffset + i];
                        var r = _mmRowRects[i];
                        bool pressed = _mobileMapPressedId == 100 + i;
                        int reqLv = EffectiveRequiredLevel(map, state);
                        bool lvOk = state != null && state.Level >= reqLv && state.MasterLevel >= map.RequiredMasterLevel;
                        bool zenOk = state != null && state.InventoryZen >= map.RequiredZen;

                        Color rowBg = pressed && map.CanMove
                            ? new Color(118, 72, 24)
                            : map.CanMove
                                ? ((i % 2 == 0) ? new Color(28, 25, 34) : new Color(22, 20, 28))
                                : new Color(18, 16, 20);
                        Color rowBd = pressed && map.CanMove
                            ? new Color(255, 214, 102)
                            : map.CanMove ? new Color(92, 78, 52) : new Color(48, 44, 52);

                        DrawMapBox(sb, pixel, r, rowBg * a, rowBd * a);
                        if (map.CanMove)
                            sb.Draw(pixel, new Rectangle(r.X + 1, r.Y + 1, 4, r.Height - 2), new Color(220, 174, 72) * a);

                        string mapLabel = FormatMapName(map);
                        Color nameCol = map.CanMove ? new Color(248, 242, 224) : new Color(115, 110, 112);
                        DrawMapTextLeft(sb, font, mapLabel, new Rectangle(r.X + 12, r.Y, 220, r.Height), 0.64f, nameCol * a);

                        string lvLabel = FormatRequiredLevel(map, reqLv);
                        Color lvCol = lvOk ? new Color(165, 232, 182) : new Color(245, 102, 102);
                        DrawMapTextRight(sb, font, $"Lv.{lvLabel}", new Rectangle(r.X + 234, r.Y, 92, r.Height), 0.58f, lvCol * a);

                        string zenLabel = map.RequiredZen == 0 ? "Miễn phí" : map.RequiredZen.ToString("N0");
                        Color zenCol = zenOk ? new Color(255, 212, 104) : new Color(245, 102, 102);
                        DrawMapTextRight(sb, font, zenLabel, new Rectangle(r.X + 332, r.Y, r.Width - 344, r.Height), 0.56f, zenCol * a);
                    }
                }

                // Footer navigation bar: [TRƯỚC]  Trang X/Y  Zen: ...  [SAU]
                int maxScroll = Math.Max(0, total - MobileMapVisibleRows);
                bool canPrev = _currentScrollOffset > 0;
                bool canNext = _currentScrollOffset < maxScroll;

                DrawMapBox(sb, pixel, _mmPrevBtnRect,
                    (canPrev ? (_mobileMapPressedId == 1 ? new Color(156, 86, 22) : new Color(44, 34, 24)) : new Color(24, 22, 28)) * a,
                    (canPrev ? new Color(216, 172, 82) : new Color(68, 64, 70)) * a);
                DrawMapTextCenter(sb, font, "« LÊN", _mmPrevBtnRect, 0.62f, (canPrev ? Color.White : new Color(100, 96, 102)) * a);

                DrawMapBox(sb, pixel, _mmNextBtnRect,
                    (canNext ? (_mobileMapPressedId == 2 ? new Color(156, 86, 22) : new Color(44, 34, 24)) : new Color(24, 22, 28)) * a,
                    (canNext ? new Color(216, 172, 82) : new Color(68, 64, 70)) * a);
                DrawMapTextCenter(sb, font, "XUỐNG »", _mmNextBtnRect, 0.62f, (canNext ? Color.White : new Color(100, 96, 102)) * a);

                int curPage = (_currentScrollOffset / MobileMapVisibleRows) + 1;
                int totalPages = Math.Max(1, (total + MobileMapVisibleRows - 1) / MobileMapVisibleRows);
                uint myZen = state?.InventoryZen ?? 0;
                string midInfo = $"Trang {curPage}/{totalPages}  •  Zen: {myZen:N0}";
                DrawMapTextCenter(sb, font, midInfo, new Rectangle(_mmPrevBtnRect.Right + 6, _mmPrevBtnRect.Y, _mmNextBtnRect.X - _mmPrevBtnRect.Right - 12, _mmPrevBtnRect.Height), 0.54f, new Color(246, 214, 126) * a);
            }
            finally
            {
                scope?.Dispose();
            }
        }

        private static void DrawMapBox(SpriteBatch sb, Texture2D pixel, Rectangle r, Color bg, Color border)
        {
            sb.Draw(pixel, r, bg);
            sb.Draw(pixel, new Rectangle(r.X, r.Y, r.Width, 1), border);
            sb.Draw(pixel, new Rectangle(r.X, r.Bottom - 1, r.Width, 1), border * 0.7f);
            sb.Draw(pixel, new Rectangle(r.X, r.Y, 1, r.Height), border * 0.85f);
            sb.Draw(pixel, new Rectangle(r.Right - 1, r.Y, 1, r.Height), border * 0.85f);
        }

        private static void DrawMapTextLeft(SpriteBatch sb, SpriteFont font, string text, Rectangle r, float maxScale, Color color)
        {
            if (string.IsNullOrEmpty(text)) return;
            var sz = font.MeasureString(text);
            float sc = MathF.Min(maxScale, (r.Width - 4f) / MathF.Max(1f, sz.X));
            float y = r.Y + (r.Height - sz.Y * sc) / 2f;
            sb.DrawString(font, text, new Vector2(r.X + 1f, y + 1f), Color.Black * 0.85f, 0f, Vector2.Zero, sc, SpriteEffects.None, 0f);
            sb.DrawString(font, text, new Vector2(r.X, y), color, 0f, Vector2.Zero, sc, SpriteEffects.None, 0f);
        }

        private static void DrawMapTextRight(SpriteBatch sb, SpriteFont font, string text, Rectangle r, float maxScale, Color color)
        {
            if (string.IsNullOrEmpty(text)) return;
            var sz = font.MeasureString(text);
            float sc = MathF.Min(maxScale, (r.Width - 4f) / MathF.Max(1f, sz.X));
            float x = r.Right - sz.X * sc;
            float y = r.Y + (r.Height - sz.Y * sc) / 2f;
            sb.DrawString(font, text, new Vector2(x + 1f, y + 1f), Color.Black * 0.85f, 0f, Vector2.Zero, sc, SpriteEffects.None, 0f);
            sb.DrawString(font, text, new Vector2(x, y), color, 0f, Vector2.Zero, sc, SpriteEffects.None, 0f);
        }

        private static void DrawMapTextCenter(SpriteBatch sb, SpriteFont font, string text, Rectangle r, float maxScale, Color color)
        {
            if (string.IsNullOrEmpty(text)) return;
            var sz = font.MeasureString(text);
            float sc = MathF.Min(maxScale, (r.Width - 8f) / MathF.Max(1f, sz.X));
            float x = r.X + (r.Width - sz.X * sc) / 2f;
            float y = r.Y + (r.Height - sz.Y * sc) / 2f;
            sb.DrawString(font, text, new Vector2(x + 1f, y + 1f), Color.Black * 0.85f, 0f, Vector2.Zero, sc, SpriteEffects.None, 0f);
            sb.DrawString(font, text, new Vector2(x, y), color, 0f, Vector2.Zero, sc, SpriteEffects.None, 0f);
        }
    }
}
'''

with open("Client.Main/Controls/UI/Game/MoveCommandWindow.MobileClassic.cs", "w", encoding="utf-8") as f:
    f.write(mobile_map_cs)

with open("Client.Main/Controls/UI/Game/MoveCommandWindow.cs", "r", encoding="utf-8") as f:
    mc_src = f.read()

assert "public class MoveCommandWindow : UIControl" in mc_src, "MoveCommandWindow class decl not found"
mc_src = mc_src.replace("public class MoveCommandWindow : UIControl", "public partial class MoveCommandWindow : UIControl", 1)

old_mc_upd = """            if (IsModern)
            {
                UpdateOrnate(mouse, playerState);
                return;
            }"""
new_mc_upd = """            if (IsModern)
            {
                UpdateOrnate(mouse, playerState);
                return;
            }
            UpdateMobileClassicMap(playerState);
            return;"""
assert old_mc_upd in mc_src, "MoveCommandWindow Update IsModern block not found"
mc_src = mc_src.replace(old_mc_upd, new_mc_upd, 1)

old_mc_draw = """            if (IsModern)
            {
                DrawOrnate();
                return;
            }
            base.Draw(gameTime);"""
new_mc_draw = """            if (IsModern)
            {
                DrawOrnate();
                return;
            }
            DrawMobileClassicMap();"""
assert old_mc_draw in mc_src, "MoveCommandWindow Draw IsModern block not found"
mc_src = mc_src.replace(old_mc_draw, new_mc_draw, 1)

with open("Client.Main/Controls/UI/Game/MoveCommandWindow.cs", "w", encoding="utf-8") as f:
    f.write(mc_src)
print("[v3.6] Installed centered 480x540 touch-scrollable Mobile Map Warp Window.")


# ------------------------------------------------------------------
# 14. MU Phuong Hoang v3.7 — Screen Fit Option + Mobile Item Inspector + Valuable Drop Guard
# ------------------------------------------------------------------

# 14a. Screen Fit Mode (ScaleMode.Uniform vs ScaleMode.Stretch) in MuGame.cs + SettingsCatalog.cs
with open("Client.Main/MuGame.cs", "r", encoding="utf-8") as f:
    mg_src = f.read()

old_android_init_scale = """                UiScaler.Configure(
                    screenSize.X,
                    screenSize.Y,
                    Constants.BASE_UI_WIDTH,
                    Constants.BASE_UI_HEIGHT,
                    ScaleMode.Stretch);"""
new_android_init_scale = """                UiScaler.Configure(
                    screenSize.X,
                    screenSize.Y,
                    Constants.BASE_UI_WIDTH,
                    Constants.BASE_UI_HEIGHT,
                    Constants.MOBILE_STRETCH_SCREEN ? ScaleMode.Stretch : ScaleMode.Uniform);"""
assert old_android_init_scale in mg_src, "MuGame Android init UiScaler.Configure not found"
mg_src = mg_src.replace(old_android_init_scale, new_android_init_scale, 2)

old_android_apply_scale = """                UiScaler.Configure(
                    screenSize.X,
                    screenSize.Y,
                    Math.Max(1, graphics.UiVirtualWidth),
                    Math.Max(1, graphics.UiVirtualHeight),
                    ScaleMode.Stretch);"""
new_android_apply_scale = """                UiScaler.Configure(
                    screenSize.X,
                    screenSize.Y,
                    Math.Max(1, graphics.UiVirtualWidth),
                    Math.Max(1, graphics.UiVirtualHeight),
                    Constants.MOBILE_STRETCH_SCREEN ? ScaleMode.Stretch : ScaleMode.Uniform);"""
assert old_android_apply_scale in mg_src, "MuGame Android ApplyGraphicsOptions UiScaler.Configure not found"
mg_src = mg_src.replace(old_android_apply_scale, new_android_apply_scale, 2)

old_scale_helper_anchor = "        public void ApplyGraphicsOptions()"
new_scale_helper_anchor = """        public void ApplyMobileScreenScaleMode(bool stretch)
        {
            Constants.MOBILE_STRETCH_SCREEN = stretch;
            var mode = stretch ? ScaleMode.Stretch : ScaleMode.Uniform;
            var graphics = AppSettings?.Graphics;
            int vw = Math.Max(1, graphics?.UiVirtualWidth ?? Constants.BASE_UI_WIDTH);
            int vh = Math.Max(1, graphics?.UiVirtualHeight ?? Constants.BASE_UI_HEIGHT);
            int aw = GraphicsDevice?.PresentationParameters.BackBufferWidth ?? UiScaler.ActualSize.X;
            int ah = GraphicsDevice?.PresentationParameters.BackBufferHeight ?? UiScaler.ActualSize.Y;
            if (OperatingSystem.IsAndroid() || OperatingSystem.IsIOS())
            {
                var sz = GetActualScreenSize();
                if (sz.X > 0 && sz.Y > 0) { aw = sz.X; ah = sz.Y; }
            }
            if (aw > 0 && ah > 0)
            {
                UiScaler.Configure(aw, ah, vw, vh, mode);
                _scaleFactor = UiScaler.Scale;
            }
        }

        public void ApplyGraphicsOptions()"""
assert old_scale_helper_anchor in mg_src, "MuGame ApplyGraphicsOptions anchor not found"
mg_src = mg_src.replace(old_scale_helper_anchor, new_scale_helper_anchor, 1)

with open("Client.Main/MuGame.cs", "w", encoding="utf-8") as f:
    f.write(mg_src)

with open("Client.Main/Controls/UI/Game/PauseMenu/Settings/SettingsCatalog.cs", "r", encoding="utf-8") as f:
    sc_src = f.read()

old_screen_hdr = 'var list = new List<SettingOption> { new SettingHeader { Label = "Màn hình" } };'
new_screen_hdr = """var list = new List<SettingOption>
            {
                new SettingHeader { Label = "Màn hình" },
                new SettingChoice
                {
                    Label = "Độ co màn hình",
                    Description = "Chọn giữ đúng tỉ lệ gốc của game hoặc kéo vừa kín toàn bộ màn hình điện thoại.",
                    Choices = new[] { "Mặc định (Giữ tỉ lệ)", "Kéo vừa màn hình" },
                    GetIndex = () => Constants.MOBILE_STRETCH_SCREEN ? 1 : 0,
                    SetIndex = i => MuGame.Instance?.ApplyMobileScreenScaleMode(i == 1)
                }
            };"""
assert old_screen_hdr in sc_src, "SettingsCatalog Màn hình header not found"
sc_src = sc_src.replace(old_screen_hdr, new_screen_hdr, 1)

with open("Client.Main/Controls/UI/Game/PauseMenu/Settings/SettingsCatalog.cs", "w", encoding="utf-8") as f:
    f.write(sc_src)
print("[v3.7] Added Screen Fit option (Mặc định giữ tỉ lệ / Kéo vừa màn hình) to Settings -> Hiển thị.")

# 14b & 14c. InventoryControl.MobileTouch.cs + InventoryControl.cs hooks:
#   - 1-Tap Mobile Item Inspector & Quick-Action Panel (Tooltip + MẶC ĐỒ / THÁO ĐỒ / SỬ DỤNG / GẮN Ô NHANH / BÁN / DI CHUYỂN / VỨT ĐỒ)
#   - Double-tap shortcut (Equip / Unequip / Use)
#   - Valuable-item confirmation popup (RequestDialog.Show) before dropping to ground!
mobile_inv_cs = r'''using System;
using System.Collections.Generic;
using System.Threading.Tasks;
using Client.Main.Controllers;
using Client.Main.Controls.UI;
using Client.Main.Controls.UI.Game.Common;
using Client.Main.Core.Utilities;
using Client.Main.Graphics;
using Client.Main.Helpers;
using Client.Main.Models;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using Microsoft.Xna.Framework.Input;
using Microsoft.Xna.Framework.Input.Touch;

namespace Client.Main.Controls.UI.Game.Inventory
{
    public partial class InventoryControl
    {
        private InventoryItem _mobileSelectedItem;
        private int _mobileSelectedEquipSlot = -1; // >=0 if equipped, -1 if in inventory grid
        private DateTime _mobileLastTapTime = DateTime.MinValue;
        private InventoryItem _mobileLastTapItem;

        private bool _mobileInspectorTouchWasDown;
        private int _mobileInspectorPressedBtn = -1;
        private Rectangle _mobileInspectorRect;
        private Rectangle _mobileInspectorCloseRect;
        private readonly List<(Rectangle Rect, string Id, string Label, Color Bg, Color Border, Color TextColor)> _mobileActionButtons = new();

        private void ClearMobileSelection()
        {
            _mobileSelectedItem = null;
            _mobileSelectedEquipSlot = -1;
            _mobileActionButtons.Clear();
            _mobileInspectorRect = Rectangle.Empty;
        }

        /// <summary>
        /// Checks whether an item is considered valuable and requires confirmation before dropping on the ground.
        /// </summary>
        public static bool IsValuableItem(InventoryItem item)
        {
            if (item?.Definition == null)
                return false;

            var def = item.Definition;
            var det = item.Details;

            if (det.IsExcellent || det.ExcellentFlags > 0 || det.IsAncient || det.HasLuck || det.HasSkill)
                return true;
            if (det.Level >= 4 || item.Level >= 4 || det.SocketCount > 0 || det.OptionLevel >= 2)
                return true;
            if (def.IsJewel() || def.IsUpgradeJewel())
                return true;

            int g = def.Group;
            int id = def.Id;
            // Group 12: Wings, Capes, Chaos, Packed Jewels
            if (g == 12 && ((id >= 0 && id <= 6) || id == 15 || id == 30 || id == 31 ||
                            (id >= 36 && id <= 43) || id == 49 || id == 50 || (id >= 130 && id <= 143)))
                return true;
            // Group 13: Dinorant, Dark Horse, Dark Raven, Loch's Feather, BC/CC Tickets, Cape of Lord, Fenrir, Condor
            if (g == 13 && (id == 3 || id == 4 || id == 5 || id == 14 || id == 18 || id == 29 ||
                            id == 30 || id == 37 || id == 51 || id == 52 || id == 53))
                return true;
            // Group 14: Box of Luck/Kundun, Jewels, DS Invitation, Harmony/Gemstone/Refine
            if (g == 14 && (id == 11 || id == 13 || id == 14 || id == 16 || id == 19 ||
                            id == 22 || id == 31 || (id >= 41 && id <= 44)))
                return true;

            return false;
        }

        private static string FormatValuableItemName(InventoryItem item)
        {
            string baseName = item?.Definition?.Name ?? "Vật phẩm";
            int lv = Math.Max(item?.Level ?? 0, item?.Details.Level ?? 0);
            string prefix = string.Empty;
            if (item != null && item.Details.IsAncient) prefix = "Thần ";
            else if (item != null && item.Details.IsExcellent) prefix = "Hoàn Hảo ";
            return lv > 0 ? $"{prefix}{baseName} +{lv}" : $"{prefix}{baseName}";
        }

        private void ExecuteDropItemToGround(byte slotIndex, byte tileX, byte tileY)
        {
            if (_networkManager == null)
                return;

            _ = Task.Run(async () =>
            {
                var svc = _networkManager.GetCharacterService();
                await svc.SendDropItemRequestAsync(tileX, tileY, slotIndex);
                await Task.Delay(1200);
                var state = _networkManager?.GetCharacterState();
                if (state != null && state.HasInventoryItem(slotIndex))
                {
                    MuGame.ScheduleOnMainThread(() => state.RaiseInventoryChanged());
                }
            });
        }

        private void RequestDropItemWithConfirm(InventoryItem item, byte slotIndex, byte tileX, byte tileY, bool wasPickedUp)
        {
            if (item == null || _networkManager == null)
                return;

            if (IsValuableItem(item))
            {
                if (wasPickedUp)
                    RestorePickedItemToOriginalLocation();
                ClearMobileSelection();

                string displayName = FormatValuableItemName(item);
                RequestDialog.Show(
                    $"Bạn có chắc chắn muốn vứt\n[{displayName}]\nxuống đất không?\n(Vật phẩm quý giá có thể bị mất!)",
                    onAccept: () => ExecuteDropItemToGround(slotIndex, tileX, tileY),
                    onReject: null,
                    acceptText: "Vứt đồ",
                    rejectText: "Giữ lại");
                return;
            }

            if (wasPickedUp)
                ReleasePickedItem();
            ClearMobileSelection();
            ExecuteDropItemToGround(slotIndex, tileX, tileY);
        }

        /// <summary>
        /// Determines the target equipment slot (0..11) for an item in the inventory bag.
        /// Returns -1 if the item is not equippable.
        /// </summary>
        private int ResolveEquipSlotForItem(InventoryItem item)
        {
            var def = item?.Definition;
            if (def == null) return -1;
            int g = def.Group;
            int id = def.Id;

            if (g >= 0 && g <= 3) // Swords, Axes, Maces, Spears
            {
                if (def.TwoHanded) return 0;
                if (!_equippedItems.ContainsKey(0)) return 0;
                if (!_equippedItems.ContainsKey(1)) return 1;
                return 0;
            }
            if (g == 4) // Bows & Crossbows (Arrows=15, Bolts=7 go to offhand; Bows usually slot 1 or 0)
            {
                if (id == 7 || id == 15) return 1; // Bolts / Arrows
                if (!_equippedItems.ContainsKey(1)) return 1;
                return 0;
            }
            if (g == 5) // Staffs / Books
            {
                if (def.TwoHanded) return 0;
                return !_equippedItems.ContainsKey(0) ? 0 : 1;
            }
            if (g == 6) return 1; // Shields
            if (g == 7) return 2; // Helm
            if (g == 8) return 3; // Armor
            if (g == 9) return 4; // Pants
            if (g == 10) return 5; // Gloves
            if (g == 11) return 6; // Boots
            if (g == 12 && ((id >= 0 && id <= 6) || (id >= 36 && id <= 43) || id == 49 || id == 50 || (id >= 130 && id <= 135)))
                return 7; // Wings / Capes
            if (g == 13)
            {
                if (id == 30) return 7; // Cape of Lord
                if (id <= 5 || id == 37 || id == 64 || id == 65 || id == 67 || id == 80 || id == 106 || id == 123)
                    return 8; // Pet / Helper
                if (id == 12 || id == 13 || (id >= 25 && id <= 28) || id == 38)
                    return 9; // Pendant
                if (id == 8 || id == 9 || id == 10 || (id >= 20 && id <= 24) || (id >= 39 && id <= 42) || id == 68 || id == 76 || id == 122)
                    return !_equippedItems.ContainsKey(10) ? 10 : (!_equippedItems.ContainsKey(11) ? 11 : 10); // Rings
            }
            return -1;
        }

        private bool IsQuickUsableItem(InventoryItem item)
        {
            var def = item?.Definition;
            if (def == null) return false;
            if (def.IsUpgradeJewel()) return false;
            if (def.IsConsumable()) return true;
            // Event tickets, Fruits, Skill Scrolls/Orbs, Boxes
            if (def.Group == 12 && ((def.Id >= 7 && def.Id <= 24) || def.Id == 35 || def.Id == 44 || def.Id == 48)) return true;
            if (def.Group == 13 && (def.Id == 15 || def.Id == 18 || def.Id == 29 || def.Id == 51)) return true;
            if (def.Group == 14 && (def.Id <= 11 || def.Id == 19 || (def.Id >= 32 && def.Id <= 40))) return true;
            if (def.Group == 15) return true; // Magic scrolls
            return false;
        }

        private Point FindFreeBagSlot(int width, int height)
        {
            for (int y = 0; y <= Rows - height; y++)
            {
                for (int x = 0; x <= Columns - width; x++)
                {
                    bool fits = true;
                    for (int dy = 0; dy < height && fits; dy++)
                    {
                        for (int dx = 0; dx < width; dx++)
                        {
                            if (_itemGrid[x + dx, y + dy] != null)
                            {
                                fits = false;
                                break;
                            }
                        }
                    }
                    if (fits) return new Point(x, y);
                }
            }
            return new Point(-1, -1);
        }

        private bool TryAutoEquipMobileItem(InventoryItem item)
        {
            if (item == null || _networkManager == null) return false;
            int targetSlot = ResolveEquipSlotForItem(item);
            if (targetSlot < 0) return false;

            if (_equippedItems.ContainsKey((byte)targetSlot))
            {
                MessageWindow.Show("Ô trang bị đang có đồ.\nHãy chạm vào món đang mặc và chọn THÁO ĐỒ trước.");
                return false;
            }

            byte fromSlot = (byte)(InventorySlotOffsetConstant + (item.GridPosition.Y * Columns) + item.GridPosition.X);
            byte toSlot = (byte)targetSlot;

            RemoveItemFromGrid(item);
            _items.Remove(item);
            _equippedItems[toSlot] = item;

            var svc = _networkManager.GetCharacterService();
            var version = _networkManager.TargetVersion;
            var raw = item.RawData ?? Array.Empty<byte>();
            var state = _networkManager.GetCharacterState();
            state.StashPendingInventoryMove(fromSlot, toSlot);
            _ = Task.Run(async () =>
            {
                await svc.SendItemMoveRequestAsync(fromSlot, toSlot, version, raw);
                await Task.Delay(1200);
                if (_networkManager != null && state.IsInventoryMovePending(fromSlot, toSlot))
                {
                    MuGame.ScheduleOnMainThread(() => state.RaiseInventoryChanged());
                }
            });

            SoundController.Instance.PlayBuffer("Sound/iButtonClick.wav");
            ClearMobileSelection();
            return true;
        }

        private bool TryAutoUnequipMobileItem(InventoryItem item, int equipSlot)
        {
            if (item?.Definition == null || equipSlot < 0 || _networkManager == null) return false;

            Point freePos = FindFreeBagSlot(item.Definition.Width, item.Definition.Height);
            if (freePos.X < 0)
            {
                MessageWindow.Show("Túi đồ không còn đủ ô trống để tháo trang bị này.");
                return false;
            }

            byte fromSlot = (byte)equipSlot;
            byte toSlot = (byte)(InventorySlotOffsetConstant + (freePos.Y * Columns) + freePos.X);

            _equippedItems.Remove(fromSlot);
            item.GridPosition = freePos;
            AddItem(item);

            var svc = _networkManager.GetCharacterService();
            var version = _networkManager.TargetVersion;
            var raw = item.RawData ?? Array.Empty<byte>();
            var state = _networkManager.GetCharacterState();
            state.StashPendingInventoryMove(fromSlot, toSlot);
            _ = Task.Run(async () =>
            {
                await svc.SendItemMoveRequestAsync(fromSlot, toSlot, version, raw);
                await Task.Delay(1200);
                if (_networkManager != null && state.IsInventoryMovePending(fromSlot, toSlot))
                {
                    MuGame.ScheduleOnMainThread(() => state.RaiseInventoryChanged());
                }
            });

            SoundController.Instance.PlayBuffer("Sound/iButtonClick.wav");
            ClearMobileSelection();
            return true;
        }

        private bool TryUseMobileItem(InventoryItem item)
        {
            if (item == null || _networkManager == null) return false;

            if (TryUseEventTicket(item) || TryUseFruit(item))
            {
                ClearMobileSelection();
                return true;
            }

            if (item.Definition?.IsUpgradeJewel() == true)
                return false;

            byte itemSlot = (byte)(InventorySlotOffsetConstant + (item.GridPosition.Y * Columns) + item.GridPosition.X);
            string nm = item.Definition?.Name?.ToLowerInvariant() ?? string.Empty;
            SoundController.Instance.PlayBuffer(nm.Contains("apple") || nm.Contains("táo") ? "Sound/pEatApple.wav" : "Sound/pDrink.wav");

            var svc = _networkManager.GetCharacterService();
            _ = Task.Run(async () =>
            {
                await svc.SendConsumeItemRequestAsync(itemSlot);
                await Task.Delay(300);
                var state = _networkManager?.GetCharacterState();
                if (state != null)
                {
                    MuGame.ScheduleOnMainThread(() => state.RaiseInventoryChanged());
                }
            });

            ClearMobileSelection();
            return true;
        }

        private void PickUpMobileSelectedItem()
        {
            if (_mobileSelectedItem == null) return;
            var item = _mobileSelectedItem;
            int eqSlot = _mobileSelectedEquipSlot;
            ClearMobileSelection();

            if (eqSlot >= 0)
            {
                if (_equippedItems.Remove((byte)eqSlot))
                {
                    _pickedItemRenderer.PickUpItem(item);
                    _pickedFromEquipSlot = eqSlot;
                    _pickedItemOriginalGrid = new Point(-1, -1);
                    _pickedAtMousePos = ToLayout(MuGame.Instance.UiMouseState.Position);
                    _itemDragMoved = false;
                }
            }
            else
            {
                _pickedItemRenderer.PickUpItem(item);
                _pickedItemOriginalGrid = item.GridPosition;
                _pickedFromEquipSlot = -1;
                _pickedAtMousePos = ToLayout(MuGame.Instance.UiMouseState.Position);
                _itemDragMoved = false;
                RemoveItemFromGrid(item);
                _items.Remove(item);
            }
            SoundController.Instance.PlayBuffer("Sound/iButtonClick.wav");
        }

        private void OnMobileItemTapped(InventoryItem item, int equipSlot)
        {
            if (item == null) return;

            // Double-tap shortcut: instant Equip / Unequip / Use!
            DateTime now = DateTime.Now;
            if (_mobileLastTapItem == item && (now - _mobileLastTapTime).TotalMilliseconds < 380)
            {
                _mobileLastTapItem = null;
                _mobileLastTapTime = DateTime.MinValue;
                if (equipSlot >= 0)
                {
                    TryAutoUnequipMobileItem(item, equipSlot);
                }
                else if (ResolveEquipSlotForItem(item) >= 0)
                {
                    TryAutoEquipMobileItem(item);
                }
                else if (IsQuickUsableItem(item))
                {
                    TryUseMobileItem(item);
                }
                return;
            }

            _mobileLastTapItem = item;
            _mobileLastTapTime = now;
            _mobileSelectedItem = item;
            _mobileSelectedEquipSlot = equipSlot;
            SoundController.Instance.PlayBuffer("Sound/iButtonClick.wav");
        }

        private bool HandleMobileInspectorInput()
        {
            if (_mobileSelectedItem == null || _pickedItemRenderer.Item != null)
                return false;

            // Verify selected item still exists
            if (_mobileSelectedEquipSlot >= 0)
            {
                if (!_equippedItems.TryGetValue((byte)_mobileSelectedEquipSlot, out var curEq) || curEq != _mobileSelectedItem)
                {
                    ClearMobileSelection();
                    return false;
                }
            }
            else if (!_items.Contains(_mobileSelectedItem))
            {
                ClearMobileSelection();
                return false;
            }

            if (_mobileInspectorRect.Width <= 0)
                return false;

            Point pt = Point.Zero;
            bool isDown = false;
            bool justPressed = false;

            var touches = MuGame.Instance.Touch;
            if (touches.Count > 0)
            {
                for (int i = 0; i < touches.Count; i++)
                {
                    var t = touches[i];
                    if (t.State == TouchLocationState.Pressed || t.State == TouchLocationState.Moved)
                    {
                        var vp = UiScaler.ToVirtual(t.Position);
                        var p = new Point((int)vp.X, (int)vp.Y);
                        if (_mobileInspectorRect.Contains(p))
                        {
                            pt = p;
                            isDown = true;
                            if (t.State == TouchLocationState.Pressed && !_mobileInspectorTouchWasDown)
                                justPressed = true;
                            break;
                        }
                    }
                }
                _mobileInspectorTouchWasDown = isDown;
            }
            else
            {
                _mobileInspectorTouchWasDown = false;
                var mouse = MuGame.Instance.UiMouseState;
                var prev = MuGame.Instance.PrevUiMouseState;
                if (_mobileInspectorRect.Contains(mouse.Position))
                {
                    isDown = mouse.LeftButton == ButtonState.Pressed;
                    justPressed = isDown && prev.LeftButton == ButtonState.Released;
                    pt = mouse.Position;
                }
            }

            _mobileInspectorPressedBtn = -1;
            if (!isDown)
                return false;

            Scene?.SetMouseInputConsumed();

            if (_mobileInspectorCloseRect.Contains(pt))
            {
                _mobileInspectorPressedBtn = 999;
                if (justPressed) ClearMobileSelection();
                return true;
            }

            for (int i = 0; i < _mobileActionButtons.Count; i++)
            {
                if (_mobileActionButtons[i].Rect.Contains(pt))
                {
                    _mobileInspectorPressedBtn = i;
                    if (justPressed)
                        ExecuteMobileAction(_mobileActionButtons[i].Id);
                    return true;
                }
            }

            return true;
        }

        private void ExecuteMobileAction(string actionId)
        {
            var item = _mobileSelectedItem;
            int eqSlot = _mobileSelectedEquipSlot;
            if (item == null) return;

            switch (actionId)
            {
                case "equip":
                    TryAutoEquipMobileItem(item);
                    break;
                case "unequip":
                    TryAutoUnequipMobileItem(item, eqSlot);
                    break;
                case "use":
                    TryUseMobileItem(item);
                    break;
                case "quickslot":
                    if (Scene is Client.Main.Scenes.GameScene gs && gs.ClassicBottomBar != null && item.Definition != null)
                    {
                        // Auto-pick best target quick-slot (0=HP, 1=MP, 2=SD/other)
                        int id = item.Definition.Id;
                        int slotIdx = (item.Definition.Group == 14 && (id >= 0 && id <= 3)) ? 0
                                    : (item.Definition.Group == 14 && (id >= 4 && id <= 6)) ? 1 : 2;
                        gs.ClassicBottomBar.AssignConsumableToSlot(slotIdx, item.Definition);
                        ClearMobileSelection();
                    }
                    break;
                case "sell":
                    if (NpcShopControl.IsOpen && _networkManager != null && eqSlot < 0)
                    {
                        byte sellSlot = (byte)(InventorySlotOffsetConstant + (item.GridPosition.Y * Columns) + item.GridPosition.X);
                        var svc = _networkManager.GetCharacterService();
                        _ = Task.Run(async () =>
                        {
                            await svc.SendSellItemToNpcRequestAsync(sellSlot);
                            await Task.Delay(500);
                            var st = _networkManager?.GetCharacterState();
                            if (st != null) MuGame.ScheduleOnMainThread(() => st.RaiseInventoryChanged());
                        });
                        SoundController.Instance.PlayBuffer("Sound/iButtonClick.wav");
                        ClearMobileSelection();
                    }
                    break;
                case "move":
                    PickUpMobileSelectedItem();
                    break;
                case "drop":
                    byte slotIdxDrop = eqSlot >= 0
                        ? (byte)eqSlot
                        : (byte)(InventorySlotOffsetConstant + (item.GridPosition.Y * Columns) + item.GridPosition.X);
                    var stHero = _networkManager?.GetCharacterState();
                    byte tx = stHero?.PositionX ?? 125;
                    byte ty = stHero?.PositionY ?? 125;
                    RequestDropItemWithConfirm(item, slotIdxDrop, tx, ty, wasPickedUp: false);
                    break;
            }
        }

        private void DrawMobileInspectorPanel(SpriteBatch sb)
        {
            if (_mobileSelectedItem == null || _pickedItemRenderer.Item != null || _font == null)
            {
                _mobileInspectorRect = Rectangle.Empty;
                return;
            }

            var pixel = GraphicsManager.Instance?.Pixel;
            if (pixel == null) return;

            var item = _mobileSelectedItem;
            var tooltipContext = new Core.Utilities.ItemTooltip.ItemTooltipContext
            {
                Type = Core.Utilities.ItemTooltip.ItemTooltipType.Inventory,
                NpcShopOpen = NpcShopControl.IsOpen,
                PetInfo = GetPetInfo(item)
            };
            var lines = ItemUiHelper.BuildTooltipLines(item, tooltipContext);

            // Build contextual buttons for this item
            var pendingBtns = new List<(string Id, string Label, Color Bg, Color Bd, Color Txt)>();
            if (_mobileSelectedEquipSlot >= 0)
            {
                pendingBtns.Add(("unequip", "THÁO ĐỒ", new Color(28, 86, 48), new Color(110, 235, 145), Color.White));
            }
            else
            {
                if (ResolveEquipSlotForItem(item) >= 0)
                    pendingBtns.Add(("equip", "MẶC ĐỒ", new Color(28, 86, 48), new Color(110, 235, 145), Color.White));
                if (IsQuickUsableItem(item))
                    pendingBtns.Add(("use", "SỬ DỤNG", new Color(26, 68, 128), new Color(108, 188, 255), Color.White));
                if (Client.Main.Controls.UI.Game.Hud.BottomBarControl.IsAcceptableQuickSlotItem(item.Definition))
                    pendingBtns.Add(("quickslot", "GẮN Ô NHANH", new Color(128, 76, 18), new Color(255, 204, 96), Color.White));
                if (NpcShopControl.IsOpen)
                    pendingBtns.Add(("sell", "BÁN SHOP", new Color(142, 68, 18), new Color(255, 198, 92), Color.White));
            }
            pendingBtns.Add(("move", "DI CHUYỂN", new Color(78, 60, 24), new Color(224, 182, 88), new Color(255, 238, 180)));
            pendingBtns.Add(("drop", "VỨT ĐỒ", new Color(118, 28, 28), new Color(242, 118, 112), new Color(255, 220, 220)));

            // Compute panel dimensions & position to the LEFT of Inventory window
            int panelW = 316;
            float lineScale = 0.56f;
            int lineH = 19;
            int headerH = 34;
            int maxLines = Math.Min(lines.Count, 17);
            int textBlockH = Math.Max(48, maxLines * lineH + 14);
            int btnRows = (pendingBtns.Count + 1) / 2;
            int btnBlockH = btnRows * 42 + 10;
            int panelH = Math.Min(UiScaler.VirtualSize.Y - 126, headerH + textBlockH + btnBlockH + 14);

            int invLeft = DisplayRectangle.X;
            int px = invLeft - panelW - 10;
            if (px < 10) px = Math.Max(10, Math.Min(UiScaler.VirtualSize.X - panelW - 10, DisplayRectangle.Right + 10));
            int py = Math.Clamp(DisplayRectangle.Y, 44, Math.Max(44, UiScaler.VirtualSize.Y - 76 - panelH));

            _mobileInspectorRect = new Rectangle(px, py, panelW, panelH);
            _mobileInspectorCloseRect = new Rectangle(px + panelW - 38, py + 4, 32, 26);

            // Draw outer frame
            sb.Draw(pixel, new Rectangle(px - 2, py - 2, panelW + 4, panelH + 4), Color.Black * 0.65f);
            Color borderCol = item.Details.IsExcellent ? new Color(96, 232, 132)
                            : item.Details.IsAncient ? new Color(102, 192, 255)
                            : new Color(196, 154, 78);
            DrawMobileInvBox(sb, pixel, _mobileInspectorRect, new Color(14, 13, 19) * 0.97f, borderCol);

            // Header bar
            var hdr = new Rectangle(px + 2, py + 2, panelW - 4, headerH - 2);
            sb.Draw(pixel, hdr, new Color(32, 24, 18));
            sb.Draw(pixel, new Rectangle(hdr.X, hdr.Bottom - 1, hdr.Width, 1), borderCol * 0.8f);
            DrawMobileInvText(sb, _font, "THÔNG TIN VẬT PHẨM", new Rectangle(px + 12, py + 2, panelW - 56, headerH - 2), 0.60f, new Color(255, 224, 138), centered: false);

            // Close X
            DrawMobileInvBox(sb, pixel, _mobileInspectorCloseRect, new Color(138, 32, 32), new Color(240, 152, 130));
            DrawMobileInvText(sb, _font, "X", _mobileInspectorCloseRect, 0.62f, Color.White, centered: true);

            // Draw full tooltip lines
            int curY = py + headerH + 6;
            int maxTextBottom = py + panelH - btnBlockH - 6;
            for (int i = 0; i < lines.Count && curY + lineH <= maxTextBottom; i++)
            {
                var (text, color) = lines[i];
                if (string.IsNullOrWhiteSpace(text))
                {
                    curY += 6;
                    continue;
                }
                float sc = i == 0 ? 0.64f : lineScale;
                DrawMobileInvText(sb, _font, text, new Rectangle(px + 12, curY, panelW - 24, lineH), sc, color, centered: i == 0);
                curY += lineH;
            }

            // Divider above buttons
            int btnStartY = py + panelH - btnBlockH;
            sb.Draw(pixel, new Rectangle(px + 10, btnStartY - 4, panelW - 20, 1), borderCol * 0.55f);

            // Layout & Draw 2-column big thumb buttons
            _mobileActionButtons.Clear();
            int btnGap = 8;
            int colW = (panelW - 24 - btnGap) / 2;
            int btnH = 36;
            for (int i = 0; i < pendingBtns.Count; i++)
            {
                int row = i / 2;
                int col = i % 2;
                bool spanFull = (i == pendingBtns.Count - 1) && (pendingBtns.Count % 2 == 1);
                int bx = px + 12 + (spanFull ? 0 : col * (colW + btnGap));
                int bw = spanFull ? (panelW - 24) : colW;
                int by = btnStartY + 2 + row * (btnH + 6);
                var br = new Rectangle(bx, by, bw, btnH);
                var b = pendingBtns[i];
                _mobileActionButtons.Add((br, b.Id, b.Label, b.Bg, b.Bd, b.Txt));

                bool pressed = _mobileInspectorPressedBtn == i;
                var drawR = pressed ? new Rectangle(br.X + 1, br.Y + 1, br.Width - 2, br.Height - 2) : br;
                DrawMobileInvBox(sb, pixel, drawR, b.Bg, b.Bd);
                DrawMobileInvText(sb, _font, b.Label, drawR, 0.58f, b.Txt, centered: true);
            }
        }

        private static void DrawMobileInvBox(SpriteBatch sb, Texture2D pixel, Rectangle r, Color bg, Color border)
        {
            sb.Draw(pixel, r, bg);
            sb.Draw(pixel, new Rectangle(r.X, r.Y, r.Width, 1), border);
            sb.Draw(pixel, new Rectangle(r.X, r.Bottom - 1, r.Width, 1), border * 0.7f);
            sb.Draw(pixel, new Rectangle(r.X, r.Y, 1, r.Height), border * 0.85f);
            sb.Draw(pixel, new Rectangle(r.Right - 1, r.Y, 1, r.Height), border * 0.85f);
        }

        private static void DrawMobileInvText(SpriteBatch sb, SpriteFont font, string text, Rectangle r, float maxScale, Color color, bool centered)
        {
            if (string.IsNullOrEmpty(text)) return;
            var sz = font.MeasureString(text);
            float sc = MathF.Min(maxScale, (r.Width - 6f) / MathF.Max(1f, sz.X));
            float x = centered ? r.X + (r.Width - sz.X * sc) / 2f : r.X;
            float y = r.Y + (r.Height - sz.Y * sc) / 2f;
            sb.DrawString(font, text, new Vector2(x + 1f, y + 1f), Color.Black * 0.88f, 0f, Vector2.Zero, sc, SpriteEffects.None, 0f);
            sb.DrawString(font, text, new Vector2(x, y), color, 0f, Vector2.Zero, sc, SpriteEffects.None, 0f);
        }
    }
}
'''

with open("Client.Main/Controls/UI/Game/Inventory/InventoryControl.MobileTouch.cs", "w", encoding="utf-8") as f:
    f.write(mobile_inv_cs)

# Add public helper AssignConsumableToSlot on BottomBarControl for quick-slot button in Mobile Inspector
with open("Client.Main/Controls/UI/Game/Hud/Classic/BottomBarControl.cs", "r", encoding="utf-8") as f:
    bb_src = f.read()
old_bb_try = "        public bool TryAssignDraggedItemAt(InventoryItem item, Point virtualPos)"
new_bb_try = """        public void AssignConsumableToSlot(int slotIndex, ItemDefinition def)
        {
            if (slotIndex < 0 || slotIndex > 2 || !IsAcceptableQuickSlotItem(def))
                return;
            _hud?.SetItemAssignmentAt(slotIndex, ((byte)def.Group, def.Id));
            SoundController.Instance.PlayBuffer("Sound/iButtonClick.wav");
        }

        public bool TryAssignDraggedItemAt(InventoryItem item, Point virtualPos)"""
assert old_bb_try in bb_src, "BottomBarControl TryAssignDraggedItemAt not found"
bb_src = bb_src.replace(old_bb_try, new_bb_try, 1)
with open("Client.Main/Controls/UI/Game/Hud/Classic/BottomBarControl.cs", "w", encoding="utf-8") as f:
    f.write(bb_src)

# Wire InventoryControl.cs to partial + Mobile Inspector + Valuable Drop Guard + 12px touch drag threshold
with open("Client.Main/Controls/UI/Game/Inventory/InventoryControl.cs", "r", encoding="utf-8") as f:
    inv_src = f.read()

assert "public class InventoryControl : UIControl, IUiTexturePreloadable" in inv_src, "InventoryControl class decl not found"
inv_src = inv_src.replace(
    "public class InventoryControl : UIControl, IUiTexturePreloadable",
    "public partial class InventoryControl : UIControl, IUiTexturePreloadable",
    1,
)

# Clear mobile selection on Hide()
old_inv_hide = """            Visible = false;
            if (Scene?.FocusControl == this)"""
new_inv_hide = """            ClearMobileSelection();
            Visible = false;
            if (Scene?.FocusControl == this)"""
assert old_inv_hide in inv_src, "InventoryControl Hide Visible=false not found"
inv_src = inv_src.replace(old_inv_hide, new_inv_hide, 1)

# Process Mobile Inspector touch input FIRST in Update() before inventory clicks
old_inv_upd_chrome = "            if (leftJustPressed && HandleChromeClick())"
new_inv_upd_chrome = """            if (HandleMobileInspectorInput())
            {
                return;
            }

            if (leftJustPressed && HandleChromeClick())"""
assert old_inv_upd_chrome in inv_src, "InventoryControl HandleChromeClick not found"
inv_src = inv_src.replace(old_inv_upd_chrome, new_inv_upd_chrome, 1)

# Raise accidental finger jitter threshold from 2f to 12f
assert "Vector2.Distance(current.ToVector2(), _pickedAtMousePos.ToVector2()) > 2f" in inv_src, "InventoryControl drag threshold 2f not found"
inv_src = inv_src.replace(
    "Vector2.Distance(current.ToVector2(), _pickedAtMousePos.ToVector2()) > 2f",
    "Vector2.Distance(current.ToVector2(), _pickedAtMousePos.ToVector2()) > 12f",
    1,
)

# On Android / Mobile Classic: 1-tap bag item -> open Mobile Inspector & Quick Actions (instead of instantly ripping off grid!)
old_pick_bag = """                        // Normal mode - pick up item
                        _pickedItemRenderer.PickUpItem(_hoveredItem);
                        _pickedItemOriginalGrid = _hoveredItem.GridPosition;
                        _pickedAtMousePos = mousePos;
                        _itemDragMoved = false;
                        RemoveItemFromGrid(_hoveredItem);
                        _items.Remove(_hoveredItem);
                        _hoveredItem = null;
                        _pickedFromEquipSlot = -1;"""
new_pick_bag = """                        // Mobile Classic: 1-tap opens full Info + Quick-Action Panel (Equip / Use / Move / Drop); double-tap equips/uses!
                        if (IsSeason6)
                        {
                            OnMobileItemTapped(_hoveredItem, -1);
                            Scene?.SetMouseInputConsumed();
                            return;
                        }

                        // Desktop mode - pick up item
                        _pickedItemRenderer.PickUpItem(_hoveredItem);
                        _pickedItemOriginalGrid = _hoveredItem.GridPosition;
                        _pickedAtMousePos = mousePos;
                        _itemDragMoved = false;
                        RemoveItemFromGrid(_hoveredItem);
                        _items.Remove(_hoveredItem);
                        _hoveredItem = null;
                        _pickedFromEquipSlot = -1;"""
assert old_pick_bag in inv_src, "InventoryControl normal pick bag block not found"
inv_src = inv_src.replace(old_pick_bag, new_pick_bag, 1)

# On Android / Mobile Classic: 1-tap equipped item -> open Mobile Inspector with THÁO ĐỒ / DI CHUYỂN / VỨT ĐỒ!
old_pick_eq = """                            // Normal mode - pick up equipped item
                            _pickedItemRenderer.PickUpItem(eqItem);
                            _equippedItems.Remove((byte)_hoveredEquipSlot);
                            _pickedFromEquipSlot = _hoveredEquipSlot;
                            _pickedItemOriginalGrid = new Point(-1, -1);
                            _pickedAtMousePos = mousePos;
                            _itemDragMoved = false;
                            _hoveredItem = eqItem;"""
new_pick_eq = """                            // Mobile Classic: 1-tap equipped item opens full Info + THÁO ĐỒ / DI CHUYỂN / VỨT ĐỒ!
                            if (IsSeason6)
                            {
                                OnMobileItemTapped(eqItem, _hoveredEquipSlot);
                                Scene?.SetMouseInputConsumed();
                                return;
                            }

                            // Desktop mode - pick up equipped item
                            _pickedItemRenderer.PickUpItem(eqItem);
                            _equippedItems.Remove((byte)_hoveredEquipSlot);
                            _pickedFromEquipSlot = _hoveredEquipSlot;
                            _pickedItemOriginalGrid = new Point(-1, -1);
                            _pickedAtMousePos = mousePos;
                            _itemDragMoved = false;
                            _hoveredItem = eqItem;"""
assert old_pick_eq in inv_src, "InventoryControl normal pick equip block not found"
inv_src = inv_src.replace(old_pick_eq, new_pick_eq, 1)

# Guard ground drops with Valuable Item Confirmation Popup!
old_ground_drop = """            else if (Scene?.World is Controls.WalkableWorldControl world && _network_manager_exists())
            {
                byte tileX = world.MouseTileX;
                byte tileY = world.MouseTileY;

                _ = Task.Run(async () =>
                {
                    var svc = _networkManager.GetCharacterService();
                    await svc.SendDropItemRequestAsync(tileX, tileY, slotIndex);
                    await Task.Delay(1200);
                    var state = _networkManager.GetCharacterState();
                    if (state.HasInventoryItem(slotIndex))
                    {
                        MuGame.ScheduleOnMainThread(() => state.RaiseInventoryChanged());
                    }
                });

                ReleasePickedItem();
            }"""
new_ground_drop = """            else if (Scene?.World is Controls.WalkableWorldControl world && _network_manager_exists())
            {
                byte tileX = world.MouseTileX;
                byte tileY = world.MouseTileY;
                RequestDropItemWithConfirm(item, slotIndex, tileX, tileY, wasPickedUp: true);
            }"""
assert old_ground_drop in inv_src, "InventoryControl ground drop block not found"
inv_src = inv_src.replace(old_ground_drop, new_ground_drop, 1)

# Draw Mobile Inspector Panel (instead of hover tooltip when a mobile item is selected)
old_draw_tt = "                DrawTooltip(spriteBatch);"
new_draw_tt = """                if (_mobileSelectedItem != null && _pickedItemRenderer.Item == null)
                    DrawMobileInspectorPanel(spriteBatch);
                else
                    DrawTooltip(spriteBatch);"""
assert old_draw_tt in inv_src, "InventoryControl DrawTooltip call not found"
inv_src = inv_src.replace(old_draw_tt, new_draw_tt, 1)

with open("Client.Main/Controls/UI/Game/Inventory/InventoryControl.cs", "w", encoding="utf-8") as f:
    f.write(inv_src)
print("[v3.7] Installed Mobile Item Inspector (1-tap Info + Quick Actions) & Valuable Item Drop Confirmation Popup.")


# ------------------------------------------------------------------
# 15. MU Phuong Hoang v3.8 — Hybrid Classic x Modern Ornate Edition
# ------------------------------------------------------------------

# 15a. TouchMenuControl.cs: Ornate Background + Class Emblem + Ornate Buttons + Settings Icon
top_bar_hybrid_cs = r'''using System;
using Client.Main.Controllers;
using Client.Main.Controls.UI;
using Client.Main.Controls.UI.Ornate;
using Client.Main.Core.Client;
using Client.Main.Core.Utilities;
using Client.Main.Graphics;
using Client.Main.Helpers;
using Client.Main.Models;
using Client.Main.Scenes;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using Microsoft.Xna.Framework.Input;
using Microsoft.Xna.Framework.Input.Touch;
using MUnique.OpenMU.Network.Packets;

namespace Client.Main.Controls.UI.Game.Hud
{
    /// <summary>
    /// MU Phuong Hoang v3.8 — Hybrid Classic x Modern Ornate Top Bar:
    /// Left:  [Ornate Class Emblem + Name Lv RS] [Auto] [Nhặt] [Khóa] [PK]
    /// Right: [3D] [MAP: MapName(X:Y)] [MENU (Settings Icon)]
    /// </summary>
    public sealed class TouchMenuControl : UIControl
    {
        public TouchActionButtonsControl HotbarToHide { get; set; }
        public SkillImprintControl ImprintPanel { get; set; }
        public PotionImprintControl PotionPanel { get; set; }
        public void Close() { }

        private const int BarHeight = 40;
        private Rectangle _infoRect;
        private Rectangle _autoRect;
        private Rectangle _lootRect;
        private Rectangle _tgtRect;
        private Rectangle _pkRect;
        private Rectangle _camRect;
        private Rectangle _mapRect;
        private Rectangle _menuRect;

        private int _camPresetIndex = 1;
        private static readonly float[] CamFovPresets = { 35f, 42f, 50f };
        private bool _touchWasDown;
        private int _pressedId = -1;

        public TouchMenuControl()
        {
            Interactive = true;
            AutoViewSize = false;
            LayoutRects();
        }

        private void LayoutRects()
        {
            int w = Math.Max(640, UiScaler.VirtualSize.X);
            ControlSize = new Point(w, BarHeight);
            ViewSize = ControlSize;
            X = 0;
            Y = 0;

            int y = 4;
            int h = BarHeight - 8;
            int infoW = Math.Clamp(w - 660, 150, 248);
            _infoRect = new Rectangle(6, y, infoW, h);
            _autoRect = new Rectangle(_infoRect.Right + 6, y, 74, h);
            _lootRect = new Rectangle(_autoRect.Right + 5, y, 54, h);
            _tgtRect  = new Rectangle(_lootRect.Right + 5, y, 54, h);
            _pkRect   = new Rectangle(_tgtRect.Right  + 5, y, 66, h);

            _menuRect = new Rectangle(w - 78,  y, 72,  h);
            _mapRect  = new Rectangle(w - 284, y, 200, h);
            _camRect  = new Rectangle(w - 336, y, 46,  h);
        }

        public override void Update(GameTime gameTime)
        {
            base.Update(gameTime);
            if (!Visible || Status != GameControlStatus.Ready)
                return;

            LayoutRects();

            if (HotbarToHide != null)
            {
                bool hideBar = ImprintPanel?.Visible == true || PotionPanel?.Visible == true;
                HotbarToHide.Visible = !hideBar;
            }

            if (Scene is not GameScene gs)
                return;

            Point tapPoint = Point.Zero;
            bool justPressed = false;
            bool isDown = false;

            var touches = MuGame.Instance.Touch;
            if (touches.Count > 0)
            {
                for (int i = 0; i < touches.Count; i++)
                {
                    var t = touches[i];
                    if (t.State == TouchLocationState.Pressed || t.State == TouchLocationState.Moved)
                    {
                        var vp = UiScaler.ToVirtual(t.Position);
                        var pt = new Point((int)vp.X, (int)vp.Y);
                        if (pt.Y <= BarHeight + 2)
                        {
                            tapPoint = pt;
                            isDown = true;
                            if (t.State == TouchLocationState.Pressed && !_touchWasDown)
                                justPressed = true;
                            break;
                        }
                    }
                }
                _touchWasDown = isDown;
            }
            else
            {
                _touchWasDown = false;
                var mouse = MuGame.Instance.UiMouseState;
                var prev = MuGame.Instance.PrevUiMouseState;
                if (mouse.Position.Y <= BarHeight + 2)
                {
                    isDown = mouse.LeftButton == ButtonState.Pressed;
                    justPressed = isDown && prev.LeftButton == ButtonState.Released;
                    tapPoint = new Point(mouse.Position.X, mouse.Position.Y);
                }
            }

            _pressedId = -1;
            if (!isDown) return;

            Scene.SetMouseInputConsumed();
            int hit = HitTest(tapPoint);
            if (hit >= 0)
            {
                _pressedId = hit;
                if (justPressed)
                    ExecuteAction(gs, hit);
            }
        }

        private int HitTest(Point p)
        {
            if (_autoRect.Contains(p)) return 1;
            if (_lootRect.Contains(p)) return 2;
            if (_tgtRect.Contains(p))  return 3;
            if (_pkRect.Contains(p))   return 4;
            if (_camRect.Contains(p))  return 5;
            if (_mapRect.Contains(p))  return 6;
            if (_menuRect.Contains(p)) return 7;
            return -1;
        }

        private void ExecuteAction(GameScene gs, int id)
        {
            switch (id)
            {
                case 1:
                    gs.ClassicTouchActions?.ToggleAutoBattle();
                    break;
                case 2:
                    gs.ClassicTouchActions?.TriggerQuickLoot();
                    break;
                case 3:
                    gs.ClassicTouchActions?.TriggerCycleTarget();
                    break;
                case 4:
                    Constants.MobilePkMode = !Constants.MobilePkMode;
                    SoundController.Instance.PlayBuffer("Sound/iButtonClick.wav");
                    break;
                case 5:
                    _camPresetIndex = (_camPresetIndex + 1) % CamFovPresets.Length;
                    Camera.Instance.FOV = CamFovPresets[_camPresetIndex];
                    break;
                case 6:
                    var map = gs.MoveCommandWindow;
                    if (map != null)
                    {
                        map.ToggleVisibility();
                        if (map.Visible) { map.BringToFront(); Scene.FocusControl = map; }
                    }
                    break;
                case 7:
                    var pause = gs.PauseMenu;
                    if (pause != null)
                    {
                        pause.Visible = !pause.Visible;
                        if (pause.Visible) { pause.BringToFront(); Scene.FocusControl = pause; }
                    }
                    break;
            }
        }

        private static string GetClassEmblemKey(CharacterClassNumber? cls) => cls switch
        {
            CharacterClassNumber.DarkWizard or CharacterClassNumber.SoulMaster or CharacterClassNumber.GrandMaster => "class_wizard",
            CharacterClassNumber.DarkKnight or CharacterClassNumber.BladeKnight or CharacterClassNumber.BladeMaster => "class_knight",
            CharacterClassNumber.FairyElf or CharacterClassNumber.MuseElf or CharacterClassNumber.HighElf => "class_elf",
            CharacterClassNumber.MagicGladiator or CharacterClassNumber.DuelMaster => "class_gladiator",
            CharacterClassNumber.DarkLord or CharacterClassNumber.LordEmperor => "class_lord",
            CharacterClassNumber.Summoner or CharacterClassNumber.BloodySummoner or CharacterClassNumber.DimensionMaster => "class_summoner",
            CharacterClassNumber.RageFighter or CharacterClassNumber.FistMaster => "class_fighter",
            _ => "character"
        };

        public override void Draw(GameTime gameTime)
        {
            if (!Visible || Status != GameControlStatus.Ready)
                return;

            var sb = GraphicsManager.Instance?.Sprite;
            var pixel = GraphicsManager.Instance?.Pixel;
            var font = GraphicsManager.Instance?.Font;
            if (sb == null || pixel == null)
                return;

            LayoutRects();
            var gs = Scene as GameScene;
            var st = MuGame.Network?.GetCharacterState();

            SpriteBatchScope? scope = null;
            if (!SpriteBatchScope.BatchIsBegun)
            {
                scope = new SpriteBatchScope(sb, SpriteSortMode.Deferred, BlendState.AlphaBlend,
                    SamplerState.LinearClamp, DepthStencilState.None, null, null, UiScaler.SpriteTransform);
            }

            try
            {
                int w = ControlSize.X;
                var bgTex = OrnateAssets.Background;
                if (bgTex != null)
                    sb.Draw(bgTex, new Rectangle(0, 0, w, BarHeight), new Color(215, 200, 185) * 0.92f);
                else
                    sb.Draw(pixel, new Rectangle(0, 0, w, BarHeight), new Color(12, 10, 15) * 0.92f);
                sb.Draw(pixel, new Rectangle(0, BarHeight - 2, w, 1), new Color(176, 138, 72) * 0.9f);
                sb.Draw(pixel, new Rectangle(0, BarHeight - 1, w, 1), Color.Black * 0.85f);

                // Left: Ornate Character Badge with Hand-Painted Class Emblem!
                sb.Draw(pixel, _infoRect, new Color(18, 15, 22) * 0.90f);
                sb.Draw(pixel, new Rectangle(_infoRect.X, _infoRect.Y, _infoRect.Width, 1), new Color(152, 122, 68) * 0.8f);
                sb.Draw(pixel, new Rectangle(_infoRect.X, _infoRect.Bottom - 1, _infoRect.Width, 1), new Color(92, 74, 42) * 0.8f);

                int emblemSz = _infoRect.Height - 4;
                var emblemTex = OrnateAssets.Icon(GetClassEmblemKey(st?.Class));
                int textStartX = _infoRect.X + 8;
                if (emblemTex != null)
                {
                    sb.Draw(emblemTex, new Rectangle(_infoRect.X + 3, _infoRect.Y + 2, emblemSz, emblemSz), Color.White);
                    textStartX = _infoRect.X + emblemSz + 8;
                }

                string charName = CleanAscii(st?.Name ?? "Hero");
                int lv = st?.Level ?? 1;
                int rs = st?.Resets ?? 0;
                string infoText = $"{charName}  Lv.{lv}  RS.{rs}";
                if (font != null)
                {
                    var sz = font.MeasureString(infoText);
                    float sc = MathF.Min(0.64f, (_infoRect.Right - textStartX - 6f) / MathF.Max(1f, sz.X));
                    float ty = _infoRect.Y + (_infoRect.Height - sz.Y * sc) / 2f;
                    sb.DrawString(font, infoText, new Vector2(textStartX + 1f, ty + 1f), Color.Black * 0.92f, 0f, Vector2.Zero, sc, SpriteEffects.None, 0f);
                    sb.DrawString(font, infoText, new Vector2(textStartX, ty), new Color(250, 232, 188), 0f, Vector2.Zero, sc, SpriteEffects.None, 0f);
                }

                // Combat utility buttons with Ornate button plate
                bool autoOn = gs?.ClassicTouchActions?.IsAutoBattleActive == true;
                bool tgtOn = gs?.ClassicTouchActions?.HasLockedTarget == true;
                DrawOrnateTopButton(sb, pixel, font, _autoRect, autoOn ? "Auto: BẬT" : "Auto",
                    autoOn ? new Color(28, 86, 44) : new Color(34, 28, 24),
                    autoOn ? new Color(110, 245, 142) : new Color(168, 134, 74),
                    autoOn ? new Color(178, 255, 198) : new Color(246, 228, 192),
                    _pressedId == 1, primary: autoOn);

                DrawOrnateTopButton(sb, pixel, font, _lootRect, "Nhặt",
                    new Color(28, 36, 48), new Color(128, 168, 206),
                    new Color(190, 232, 255), _pressedId == 2);

                DrawOrnateTopButton(sb, pixel, font, _tgtRect, "Khóa",
                    tgtOn ? new Color(92, 56, 18) : new Color(34, 28, 24),
                    tgtOn ? new Color(252, 200, 86) : new Color(156, 128, 76),
                    tgtOn ? new Color(255, 234, 148) : new Color(238, 218, 182),
                    _pressedId == 3, primary: tgtOn);

                bool pkOn = Constants.MobilePkMode;
                DrawOrnateTopButton(sb, pixel, font, _pkRect, pkOn ? "PK BẬT" : "PK TẮT",
                    pkOn ? new Color(148, 24, 28) : new Color(32, 30, 36),
                    pkOn ? new Color(255, 98, 98) : new Color(124, 122, 132),
                    pkOn ? new Color(255, 224, 224) : new Color(196, 202, 214),
                    _pressedId == 4);

                // Right: 3D Camera, MAP, MENU (with Ornate Settings Icon!)
                string camLabel = _camPresetIndex == 0 ? "2D" : _camPresetIndex == 1 ? "3D" : "3D+";
                DrawOrnateTopButton(sb, pixel, font, _camRect, camLabel,
                    new Color(34, 28, 24), new Color(162, 134, 80),
                    Color.White, _pressedId == 5);

                string mapName = CleanAscii(st != null ? MapDatabase.GetMapName(st.MapId) : "Lorencia");
                int px = st?.PositionX ?? 0;
                int py = st?.PositionY ?? 0;
                DrawOrnateTopButton(sb, pixel, font, _mapRect, $"MAP: {mapName} ({px}:{py})",
                    new Color(24, 22, 30), new Color(176, 142, 78),
                    new Color(255, 236, 188), _pressedId == 6);

                DrawOrnateTopButton(sb, pixel, font, _menuRect, "MENU",
                    new Color(52, 32, 22), new Color(210, 166, 86),
                    new Color(255, 230, 156), _pressedId == 7, iconName: "settings", primary: true);
            }
            finally
            {
                scope?.Dispose();
            }
        }

        private static void DrawOrnateTopButton(
            SpriteBatch sb, Texture2D pixel, SpriteFont font, Rectangle r,
            string text, Color bg, Color border, Color textColor, bool pressed,
            string iconName = null, bool primary = false)
        {
            var rect = pressed ? new Rectangle(r.X + 1, r.Y + 1, Math.Max(1, r.Width - 2), Math.Max(1, r.Height - 2)) : r;
            var btnTex = primary ? OrnateAssets.ButtonPrimary : OrnateAssets.Button;
            if (btnTex != null)
            {
                sb.Draw(btnTex, rect, Color.Lerp(Color.White, bg, 0.35f) * 0.96f);
            }
            else
            {
                sb.Draw(pixel, rect, bg * 0.94f);
            }
            sb.Draw(pixel, new Rectangle(rect.X, rect.Y, rect.Width, 1), border);
            sb.Draw(pixel, new Rectangle(rect.X, rect.Bottom - 1, rect.Width, 1), border * 0.7f);
            sb.Draw(pixel, new Rectangle(rect.X, rect.Y, 1, rect.Height), border * 0.85f);
            sb.Draw(pixel, new Rectangle(rect.Right - 1, rect.Y, 1, rect.Height), border * 0.85f);

            int textOffsetX = 0;
            if (!string.IsNullOrEmpty(iconName))
            {
                var ic = OrnateAssets.Icon(iconName);
                if (ic != null)
                {
                    int isz = rect.Height - 6;
                    sb.Draw(ic, new Rectangle(rect.X + 4, rect.Y + 3, isz, isz), Color.White);
                    textOffsetX = isz + 4;
                }
            }

            if (font == null || string.IsNullOrEmpty(text)) return;
            var sz = font.MeasureString(text);
            float availW = MathF.Max(12f, rect.Width - textOffsetX - 8f);
            float sc = MathF.Min(0.62f, availW / MathF.Max(1f, sz.X));
            float tx = rect.X + textOffsetX + (rect.Width - textOffsetX - sz.X * sc) / 2f;
            float ty = rect.Y + (rect.Height - sz.Y * sc) / 2f;
            sb.DrawString(font, text, new Vector2(tx + 1f, ty + 1f), Color.Black * 0.92f, 0f, Vector2.Zero, sc, SpriteEffects.None, 0f);
            sb.DrawString(font, text, new Vector2(tx, ty), textColor, 0f, Vector2.Zero, sc, SpriteEffects.None, 0f);
        }

        private static string CleanAscii(string input)
        {
            if (string.IsNullOrEmpty(input)) return string.Empty;
            var sb = new System.Text.StringBuilder(input.Length);
            for (int i = 0; i < input.Length; i++)
            {
                char c = input[i];
                if ((c >= 32 && c <= 126) || (c >= 0x00A0 && c <= 0x017F) || (c >= 0x01A0 && c <= 0x01B0) || (c >= 0x1EA0 && c <= 0x1EF9)) sb.Append(c);
            }
            return sb.ToString();
        }
    }
}
'''

with open("Client.Main/Controls/UI/Game/Hud/Classic/TouchMenuControl.cs", "w", encoding="utf-8") as f:
    f.write(top_bar_hybrid_cs)

# 15b. BottomBarControl.cs: Hybrid Classic Layout + Modern Ornate Hud/bar, Hud/slot, Animated HudOrb + Winged Dragon Ring, & Gold Icons!
bottom_bar_hybrid_cs = r'''using System;
using System.Threading.Tasks;
using Client.Main.Controllers;
using Client.Main.Controls.UI;
using Client.Main.Controls.UI.Game.Inventory;
using Client.Main.Controls.UI.Ornate;
using Client.Main.Core.Client;
using Client.Main.Core.Utilities;
using Client.Main.Helpers;
using Client.Main.Models;
using Client.Main.Scenes;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using Microsoft.Xna.Framework.Input;
using Microsoft.Xna.Framework.Input.Touch;

namespace Client.Main.Controls.UI.Game.Hud
{
    /// <summary>
    /// MU Phuong Hoang v3.8 — Hybrid Classic x Modern Ornate Bottom Bar:
    /// Classic muscle-memory layout wrapped in the hand-painted Modern Ornate HUD art
    /// (Hud/bar, Hud/slot, animated liquid HudOrb + winged gold Hud/orb_ring, gold medallion Icons!).
    /// </summary>
    public sealed class BottomBarControl : UIControl
    {
        private const int BarHeight = 72;
        private readonly CharacterState _state;
        private readonly ModernBottomHud _hud;

        private readonly Rectangle[] _potionRects = new Rectangle[3];
        private Rectangle _hpOrbRect;
        private Rectangle _hpRingRect;
        private Rectangle _sdBarRect;
        private Rectangle _expBarRect;
        private readonly Rectangle[] _centerBtnRects = new Rectangle[5];
        private static readonly string[] CenterBtnLabels = { "CHAT", "KỸ NĂNG", "MASTER", "BANG", "BẠN BÈ" };
        private static readonly string[] CenterBtnEmblems = { null, null, null, "guild", "friends" };
        private Rectangle _agBarRect;
        private Rectangle _mpOrbRect;
        private Rectangle _mpRingRect;
        private readonly Rectangle[] _rightIconRects = new Rectangle[3];
        private static readonly string[] RightIconLabels = { "NV", "TÚI ĐỒ", "BẢN ĐỒ" };
        private static readonly string[] RightIconNames = { "character", "inventory", "server" };

        private bool _touchWasDown;
        private int _pressedZone = -1; // 0..2 potions, 10..14 center, 20..22 right
        private float _hpSmooth = 1f, _mpSmooth = 1f;
        private double _animTime;

        // Exact opening geometry from ModernBottomHud.Frame.cs for Hud/orb_ring (384x351)
        private static readonly Vector3 OrbRingHole = new(0.621f, 0.463f, 0.625f);

        public BottomBarControl(CharacterState state, ModernBottomHud hud = null)
        {
            _state = state;
            _hud = hud;
            Interactive = true;
            AutoViewSize = false;
            LayoutBar();
        }

        private void LayoutBar()
        {
            int w = Math.Max(800, UiScaler.VirtualSize.X);
            int h = UiScaler.VirtualSize.Y;
            ControlSize = new Point(w, BarHeight);
            ViewSize = ControlSize;
            X = 0;
            Y = h - BarHeight;

            int top = Y;

            // 1. Left: 3 Direct Quick-Drink Potion Slots (52x52)
            int slotSz = 52;
            int slotGap = 6;
            int sx = 10;
            int sy = top + 10;
            for (int i = 0; i < 3; i++)
                _potionRects[i] = new Rectangle(sx + i * (slotSz + slotGap), sy, slotSz, slotSz);

            // 2. Animated Liquid HP Orb + Winged Gold Ring + Vertical Gold SD Bar
            int orbD = 66;
            float ringScale = orbD / (OrbRingHole.Z * 384f);
            int ringW = (int)MathF.Round(384f * ringScale);
            int ringH = (int)MathF.Round(351f * ringScale);
            int ringTop = h - ringH + 2;
            int orbCy = ringTop + (int)MathF.Round(OrbRingHole.Y * ringH);

            int hpCx = sx + 3 * (slotSz + slotGap) + 46;
            _hpOrbRect = new Rectangle(hpCx - orbD / 2, orbCy - orbD / 2, orbD, orbD);
            _hpRingRect = new Rectangle(hpCx - (int)MathF.Round(OrbRingHole.X * ringW), ringTop, ringW, ringH);
            _sdBarRect = new Rectangle(_hpOrbRect.Right + 10, top + 10, 13, 52);

            // 5. Right: 3 Ornate Gold Medallion Core Buttons (58x56) — NV/+ĐIỂM, TÚI ĐỒ, BẢN ĐỒ
            int iconW = 58;
            int iconH = 56;
            int iconGap = 6;
            int rightBlockW = 3 * iconW + 2 * iconGap;
            int rxStart = w - 10 - rightBlockW;
            for (int i = 0; i < 3; i++)
                _rightIconRects[i] = new Rectangle(rxStart + i * (iconW + iconGap), top + 8, iconW, iconH);

            // 4. Animated Liquid MP Orb + Winged Gold Ring + Vertical Purple AG Bar
            int mpCx = rxStart - 46;
            _mpOrbRect = new Rectangle(mpCx - orbD / 2, orbCy - orbD / 2, orbD, orbD);
            _mpRingRect = new Rectangle(mpCx - (ringW - (int)MathF.Round(OrbRingHole.X * ringW)), ringTop, ringW, ringH);
            _agBarRect = new Rectangle(_mpOrbRect.X - 10 - 13, top + 10, 13, 52);

            // 3. Center Deck: EXP Bar + 5 Ornate Gold Buttons
            int centerX = _sdBarRect.Right + 10;
            int centerW = Math.Max(250, _agBarRect.X - 10 - centerX);
            _expBarRect = new Rectangle(centerX, top + 6, centerW, 14);

            int btnGap = 6;
            int btnW = (centerW - btnGap * 4) / 5;
            int btnY = top + 25;
            int btnH = 40;
            for (int i = 0; i < 5; i++)
                _centerBtnRects[i] = new Rectangle(centerX + i * (btnW + btnGap), btnY, btnW, btnH);
        }

        public override async Task Load()
        {
            await base.Load();
            await OrnateAssets.PreloadAsync(new[]
            {
                "Hud/bar", "Hud/orb_ring", "Hud/slot", "Hud/slot_active", "Hud/liquid",
                "Icons/character", "Icons/inventory", "Icons/server", "Icons/guild", "Icons/friends",
                "Emblems/guild", "Emblems/friends", "Glyphs/zen"
            });
        }

        public static bool IsAcceptableQuickSlotItem(ItemDefinition def)
        {
            if (def == null) return false;
            if (def.IsQuickSlotConsumable() && !def.IsJewel() && !def.IsUpgradeJewel())
                return true;
            if (def.Group == 14)
            {
                int id = def.Id;
                if ((id >= 0 && id <= 10) || (id >= 35 && id <= 40))
                    return true;
            }
            return false;
        }

        public void AssignConsumableToSlot(int slotIndex, ItemDefinition def)
        {
            if (slotIndex < 0 || slotIndex > 2 || !IsAcceptableQuickSlotItem(def))
                return;
            _hud?.SetItemAssignmentAt(slotIndex, ((byte)def.Group, def.Id));
            SoundController.Instance.PlayBuffer("Sound/iButtonClick.wav");
        }

        public bool TryAssignDraggedItemAt(InventoryItem item, Point virtualPos)
        {
            if (!Visible || item?.Definition == null)
                return false;

            LayoutBar();
            for (int i = 0; i < 3; i++)
            {
                var dropZone = new Rectangle(_potionRects[i].X - 8, _potionRects[i].Y - 12, _potionRects[i].Width + 16, _potionRects[i].Height + 20);
                if (dropZone.Contains(virtualPos))
                {
                    if (!IsAcceptableQuickSlotItem(item.Definition))
                        return false;

                    _hud?.SetItemAssignmentAt(i, ((byte)item.Definition.Group, item.Definition.Id));
                    SoundController.Instance.PlayBuffer("Sound/iButtonClick.wav");
                    return true;
                }
            }
            return false;
        }

        private bool TryAutoAssignPotionForSlot(int slotIndex)
        {
            if (_hud == null) return false;
            var candidates = _hud.GetConsumableCandidates();
            if (candidates == null || candidates.Count == 0) return false;

            int[] preferred = slotIndex switch
            {
                0 => new[] { 3, 2, 1, 0 },
                1 => new[] { 6, 5, 4 },
                _ => new[] { 37, 36, 35, 40, 39, 38, 8 }
            };

            for (int p = 0; p < preferred.Length; p++)
            {
                for (int c = 0; c < candidates.Count; c++)
                {
                    var cand = candidates[c];
                    if (cand.Group == 14 && cand.Id == preferred[p] && cand.Count > 0)
                    {
                        _hud.SetItemAssignmentAt(slotIndex, (cand.Group, cand.Id));
                        return true;
                    }
                }
            }

            for (int c = 0; c < candidates.Count; c++)
            {
                var cand = candidates[c];
                if (cand.Count > 0)
                {
                    _hud.SetItemAssignmentAt(slotIndex, (cand.Group, cand.Id));
                    return true;
                }
            }
            return false;
        }

        public override bool OnClick()
        {
            base.OnClick();
            return true;
        }

        public override void Update(GameTime gameTime)
        {
            base.Update(gameTime);
            if (!Visible || Status != GameControlStatus.Ready)
                return;

            double dt = gameTime.ElapsedGameTime.TotalSeconds;
            _animTime += dt;
            uint curHp = _state?.CurrentHealth ?? 0;
            uint maxHp = Math.Max(1u, _state?.MaximumHealth ?? 1);
            uint curMp = _state?.CurrentMana ?? 0;
            uint maxMp = Math.Max(1u, _state?.MaximumMana ?? 1);
            float tHp = MathHelper.Clamp(curHp / (float)maxHp, 0f, 1f);
            float tMp = MathHelper.Clamp(curMp / (float)maxMp, 0f, 1f);
            float blend = MathF.Min(1f, (float)dt * 9f);
            _hpSmooth = MathHelper.Lerp(_hpSmooth, tHp, blend);
            _mpSmooth = MathHelper.Lerp(_mpSmooth, tMp, blend);

            LayoutBar();
            if (Scene is not GameScene gs)
                return;

            Point tapPoint = Point.Zero;
            bool justPressed = false;
            bool isDown = false;

            var touches = MuGame.Instance.Touch;
            if (touches.Count > 0)
            {
                for (int i = 0; i < touches.Count; i++)
                {
                    var t = touches[i];
                    var vp = UiScaler.ToVirtual(t.Position);
                    var pt = new Point((int)vp.X, (int)vp.Y);

                    if (t.State == TouchLocationState.Released)
                    {
                        var dragged = gs.InventoryControl?.GetDraggedItem();
                        if (dragged != null && TryAssignDraggedItemAt(dragged, pt))
                        {
                            gs.InventoryControl.ReturnPickedItemToBag();
                            Scene.SetMouseInputConsumed();
                            _touchWasDown = false;
                            _pressedZone = -1;
                            return;
                        }
                    }

                    if (t.State == TouchLocationState.Pressed || t.State == TouchLocationState.Moved)
                    {
                        if (pt.Y >= Y - 2)
                        {
                            tapPoint = pt;
                            isDown = true;
                            if (t.State == TouchLocationState.Pressed && !_touchWasDown)
                                justPressed = true;
                            break;
                        }
                    }
                }
                _touchWasDown = isDown;
            }
            else
            {
                _touchWasDown = false;
                var mouse = MuGame.Instance.UiMouseState;
                var prev = MuGame.Instance.PrevUiMouseState;
                if (mouse.Position.Y >= Y - 2)
                {
                    isDown = mouse.LeftButton == ButtonState.Pressed;
                    justPressed = isDown && prev.LeftButton == ButtonState.Released;
                    tapPoint = new Point(mouse.Position.X, mouse.Position.Y);
                }
            }

            _pressedZone = -1;
            if (!isDown) return;

            Scene.SetMouseInputConsumed();
            int zone = HitTest(tapPoint);
            _pressedZone = zone;
            if (justPressed && zone >= 0)
                HandleZoneClick(gs, zone);
        }

        private int HitTest(Point p)
        {
            for (int i = 0; i < 3; i++)
                if (_potionRects[i].Contains(p)) return i;
            for (int i = 0; i < 5; i++)
                if (_centerBtnRects[i].Contains(p)) return 10 + i;
            for (int i = 0; i < 3; i++)
                if (_rightIconRects[i].Contains(p)) return 20 + i;
            return -1;
        }

        private void HandleZoneClick(GameScene gs, int zone)
        {
            if (zone >= 0 && zone <= 2)
            {
                var dragged = gs.InventoryControl?.GetDraggedItem();
                if (dragged != null && IsAcceptableQuickSlotItem(dragged.Definition))
                {
                    _hud?.SetItemAssignmentAt(zone, ((byte)dragged.Definition.Group, dragged.Definition.Id));
                    gs.InventoryControl.ReturnPickedItemToBag();
                    SoundController.Instance.PlayBuffer("Sound/iButtonClick.wav");
                    return;
                }

                var assigned = _hud?.GetItemAssignmentAt(zone);
                int count = assigned != null ? (_hud?.CountItemInInventory(assigned.Value.Group, assigned.Value.Id) ?? 0) : 0;
                if (assigned != null && count > 0)
                {
                    _hud?.TriggerPotionSlot(zone);
                }
                else if (TryAutoAssignPotionForSlot(zone))
                {
                    _hud?.TriggerPotionSlot(zone);
                }
                return;
            }

            switch (zone)
            {
                case 10: // CHAT
                    if (gs.ChatInput != null)
                    {
                        if (gs.ChatInput.Visible)
                            gs.ChatInput.Hide();
                        else
                        {
                            gs.ChatInput.Show();
                            gs.ChatInput.BringToFront();
                            Scene.FocusControl = gs.ChatInput;
                        }
                    }
                    break;
                case 11: // KỸ NĂNG
                    if (gs.ClassicSkillImprint != null)
                    {
                        gs.ClassicSkillImprint.Toggle();
                        if (gs.ClassicSkillImprint.Visible) gs.ClassicSkillImprint.BringToFront();
                    }
                    break;
                case 12: // MASTER
                    if (gs.ClassicMasteryTree != null)
                    {
                        gs.ClassicMasteryTree.Visible = !gs.ClassicMasteryTree.Visible;
                        if (gs.ClassicMasteryTree.Visible) { gs.ClassicMasteryTree.BringToFront(); Scene.FocusControl = gs.ClassicMasteryTree; }
                    }
                    break;
                case 13: // BANG
                    if (gs.GuildInfo != null)
                    {
                        gs.GuildInfo.Toggle();
                        if (gs.GuildInfo.Visible) { gs.GuildInfo.BringToFront(); Scene.FocusControl = gs.GuildInfo; }
                    }
                    break;
                case 14: // BẠN BÈ
                    gs.FriendList?.Toggle();
                    break;

                case 20: // NV / +ĐIỂM
                    var win = gs.CharacterInfoWindow;
                    if (win != null)
                    {
                        if (win.Visible) win.HideWindow();
                        else { win.ShowWindow(); win.BringToFront(); Scene.FocusControl = win; }
                    }
                    break;
                case 21: // TÚI ĐỒ
                    if (gs.InventoryControl != null)
                    {
                        if (gs.InventoryControl.Visible)
                            gs.InventoryControl.Hide();
                        else
                            gs.InventoryControl.Show();
                    }
                    break;
                case 22: // BẢN ĐỒ
                    var map = gs.MoveCommandWindow;
                    if (map != null)
                    {
                        map.ToggleVisibility();
                        if (map.Visible) { map.BringToFront(); Scene.FocusControl = map; }
                    }
                    break;
            }
        }

        public override void Draw(GameTime gameTime)
        {
            if (!Visible || Status != GameControlStatus.Ready)
                return;

            var sb = GraphicsManager.Instance?.Sprite;
            var pixel = GraphicsManager.Instance?.Pixel;
            var font = GraphicsManager.Instance?.Font;
            if (sb == null || pixel == null)
                return;

            LayoutBar();
            _hud?.EnsureConsumableIconsCached();
            var gs = Scene as GameScene;
            bool holdingConsumable = IsAcceptableQuickSlotItem(gs?.InventoryControl?.GetDraggedItem()?.Definition);

            SpriteBatchScope? scope = null;
            if (!SpriteBatchScope.BatchIsBegun)
            {
                scope = new SpriteBatchScope(sb, SpriteSortMode.Deferred, BlendState.AlphaBlend,
                    SamplerState.LinearClamp, DepthStencilState.None, null, null, UiScaler.SpriteTransform);
            }

            try
            {
                int w = ControlSize.X;
                // Ornate Obsidian & Gold Rail Background!
                var barTex = OrnateAssets.Get("Hud/bar");
                sb.Draw(pixel, new Rectangle(0, Y, w, BarHeight), new Color(11, 9, 14) * 0.94f);
                if (barTex != null)
                    sb.Draw(barTex, new Rectangle(0, Y - 4, w, BarHeight + 6), Color.White * 0.94f);
                sb.Draw(pixel, new Rectangle(0, Y, w, 2), new Color(176, 138, 72) * 0.85f);

                // 1. Left: 3 Ornate Quick-Drink Potion Slots (HP, MP, SD)
                var ornateSlot = OrnateAssets.Get("Hud/slot");
                var ornateSlotActive = OrnateAssets.Get("Hud/slot_active");
                for (int i = 0; i < 3; i++)
                {
                    var r = _pressedZone == i ? Shrink(_potionRects[i], 2) : _potionRects[i];
                    var slotTex = (_pressedZone == i && ornateSlotActive != null) ? ornateSlotActive : ornateSlot;
                    if (slotTex != null)
                        sb.Draw(slotTex, r, Color.White);
                    else
                        DrawMetallicBox(sb, pixel, r, new Color(22, 20, 26), new Color(148, 118, 70));

                    if (holdingConsumable)
                    {
                        Color glow = new Color(102, 255, 148);
                        sb.Draw(pixel, r, glow * 0.18f);
                        sb.Draw(pixel, new Rectangle(r.X, r.Y, r.Width, 2), glow);
                        sb.Draw(pixel, new Rectangle(r.X, r.Bottom - 2, r.Width, 2), glow);
                        sb.Draw(pixel, new Rectangle(r.X, r.Y, 2, r.Height), glow);
                        sb.Draw(pixel, new Rectangle(r.Right - 2, r.Y, 2, r.Height), glow);
                    }

                    var assigned = _hud?.GetItemAssignmentAt(i);
                    if (assigned != null)
                    {
                        var icon = _hud.GetItemIconByKey(assigned.Value.Group, assigned.Value.Id);
                        int cnt = _hud.CountItemInInventory(assigned.Value.Group, assigned.Value.Id);
                        if (icon != null && !icon.IsDisposed)
                        {
                            var ir = new Rectangle(r.X + 6, r.Y + 6, r.Width - 12, r.Height - 12);
                            sb.Draw(icon, ir, cnt > 0 ? Color.White : new Color(95, 95, 95));
                        }
                        if (font != null)
                            DrawCenteredText(sb, font, cnt.ToString(), new Rectangle(r.X, r.Bottom - 16, r.Width, 14), 0.52f, Color.White);
                    }
                    else if (font != null)
                    {
                        string tag = holdingConsumable ? "THẢ" : (i == 0 ? "HP" : i == 1 ? "MP" : "SD");
                        DrawCenteredText(sb, font, tag, r, 0.56f, holdingConsumable ? new Color(165, 255, 190) : new Color(180, 158, 120));
                    }
                }

                // 2. Vertical Gold SD Bar & Purple AG Bar
                uint curSd = _state?.CurrentShield ?? 0;
                uint maxSd = Math.Max(1u, _state?.MaximumShield ?? 1);
                DrawVerticalGauge(sb, pixel, _sdBarRect, curSd / (float)maxSd,
                    new Color(246, 206, 78), new Color(138, 96, 20));

                uint curAg = _state?.CurrentAbility ?? 0;
                uint maxAg = Math.Max(1u, _state?.MaximumAbility ?? 1);
                DrawVerticalGauge(sb, pixel, _agBarRect, curAg / (float)maxAg,
                    new Color(196, 112, 242), new Color(92, 34, 134));

                // 3. Center: EXP Bar + 5 Ornate Buttons (with Modern Emblems!)
                ulong exp = _state?.Experience ?? 0;
                ulong nextExp = Math.Max(1UL, _state?.ExperienceForNextLevel ?? 1);
                float expFrac = MathHelper.Clamp((float)(exp / (double)nextExp), 0f, 1f);
                DrawMetallicBox(sb, pixel, _expBarRect, new Color(14, 11, 18), new Color(156, 122, 66));
                int expFillW = Math.Max(0, (int)((_expBarRect.Width - 2) * expFrac));
                if (expFillW > 0)
                {
                    sb.Draw(pixel, new Rectangle(_expBarRect.X + 1, _expBarRect.Y + 1, expFillW, _expBarRect.Height - 2), new Color(204, 62, 162));
                    sb.Draw(pixel, new Rectangle(_expBarRect.X + 1, _expBarRect.Y + 1, expFillW, Math.Max(1, (_expBarRect.Height - 2) / 2)), new Color(252, 132, 220) * 0.72f);
                }
                if (font != null)
                    DrawCenteredText(sb, font, $"EXP {expFrac * 100f:F1}%  ({exp:N0} / {nextExp:N0})", _expBarRect, 0.48f, new Color(220, 242, 255));

                var ornateBtn = OrnateAssets.Button;
                for (int i = 0; i < 5; i++)
                {
                    var br = _pressedZone == 10 + i ? Shrink(_centerBtnRects[i], 2) : _centerBtnRects[i];
                    if (ornateBtn != null)
                        sb.Draw(ornateBtn, br, Color.White);
                    else
                        DrawMetallicBox(sb, pixel, br, new Color(28, 22, 18), new Color(158, 126, 72));

                    int txOff = 0;
                    var embKey = CenterBtnEmblems[i];
                    if (embKey != null)
                    {
                        var emb = OrnateAssets.Emblem(embKey);
                        if (emb != null)
                        {
                            int esz = br.Height - 14;
                            sb.Draw(emb, new Rectangle(br.X + 7, br.Y + (br.Height - esz) / 2, esz, esz), Color.White);
                            txOff = esz + 4;
                        }
                    }
                    if (font != null)
                        DrawCenteredText(sb, font, CenterBtnLabels[i], new Rectangle(br.X + txOff, br.Y, br.Width - txOff, br.Height), 0.62f, new Color(252, 220, 136));
                }

                // 4. Animated Modern Liquid HP & MP Orbs framed by Winged Gold Dragon Rings!
                float time = (float)_animTime;
                uint curHp = _state?.CurrentHealth ?? 0;
                uint maxHp = Math.Max(1u, _state?.MaximumHealth ?? 1);
                float hpPct = MathHelper.Clamp(curHp / (float)maxHp, 0f, 1f);
                float hpPulse = hpPct < 0.25f ? 0.22f * (0.5f + 0.5f * MathF.Sin(time * 6.5f)) : 0f;

                uint curMp = _state?.CurrentMana ?? 0;
                uint maxMp = Math.Max(1u, _state?.MaximumMana ?? 1);
                float mpPct = MathHelper.Clamp(curMp / (float)maxMp, 0f, 1f);
                float mpPulse = mpPct < 0.15f ? 0.15f * (0.5f + 0.5f * MathF.Sin(time * 5f)) : 0f;

                HudOrb.Draw(sb, _hpOrbRect, hpPct, MathF.Max(hpPct, _hpSmooth), HudOrb.Health, hpPulse, time, 1f);
                HudOrb.Draw(sb, _mpOrbRect, mpPct, MathF.Max(mpPct, _mpSmooth), HudOrb.Mana, mpPulse, time + 17f, 1f);

                var orbRing = OrnateAssets.Get("Hud/orb_ring");
                if (orbRing != null)
                {
                    Color hpRingTint = Color.Lerp(Color.White, new Color(255, 150, 140), Math.Min(1f, hpPulse * 3f));
                    sb.Draw(orbRing, _hpRingRect, null, hpRingTint, 0f, Vector2.Zero, SpriteEffects.None, 0f);
                    sb.Draw(orbRing, _mpRingRect, null, Color.White, 0f, Vector2.Zero, SpriteEffects.FlipHorizontally, 0f);
                }

                if (font != null)
                {
                    DrawCenteredText(sb, font, curHp.ToString(), _hpOrbRect, 0.60f, Color.White);
                    DrawCenteredText(sb, font, curMp.ToString(), _mpOrbRect, 0.60f, Color.White);
                }

                // 5. Right: 3 Gorgeous Modern Ornate Gold-Ringed Medallion Icons (NV/+ĐIỂM, TÚI ĐỒ, BẢN ĐỒ)
                int unspentPts = _state?.LevelUpPoints ?? 0;
                for (int i = 0; i < 3; i++)
                {
                    var ir = _pressedZone == 20 + i ? Shrink(_rightIconRects[i], 2) : _rightIconRects[i];
                    bool highlightStats = (i == 0 && unspentPts > 0);

                    if (ornateSlot != null)
                        sb.Draw(ornateSlot, ir, highlightStats ? new Color(255, 224, 156) : Color.White);
                    else
                        DrawMetallicBox(sb, pixel, ir, new Color(36, 24, 18), new Color(188, 146, 76));

                    var iconTex = OrnateAssets.Icon(RightIconNames[i]);
                    if (iconTex != null)
                    {
                        int isz = Math.Min(ir.Width - 14, ir.Height - 18);
                        var imgRect = new Rectangle(ir.X + (ir.Width - isz) / 2, ir.Y + 3, isz, isz);
                        sb.Draw(iconTex, imgRect, Color.White);
                    }

                    if (font != null)
                    {
                        string lbl = highlightStats ? "+ĐIỂM" : RightIconLabels[i];
                        DrawCenteredText(sb, font, lbl, new Rectangle(ir.X, ir.Bottom - 15, ir.Width, 14), 0.48f,
                            highlightStats ? new Color(165, 255, 178) : new Color(252, 224, 148));
                    }

                    if (highlightStats && font != null)
                    {
                        string badge = unspentPts > 999 ? "+999" : $"+{unspentPts}";
                        var bRect = new Rectangle(ir.X + 2, ir.Y - 12, ir.Width - 4, 16);
                        DrawMetallicBox(sb, pixel, bRect, new Color(192, 58, 18), new Color(255, 228, 126));
                        DrawCenteredText(sb, font, badge, bRect, 0.48f, Color.White);
                    }
                }
            }
            finally
            {
                scope?.Dispose();
            }
        }

        private static void DrawMetallicBox(SpriteBatch sb, Texture2D pixel, Rectangle r, Color bg, Color border)
        {
            sb.Draw(pixel, r, bg);
            sb.Draw(pixel, new Rectangle(r.X, r.Y, r.Width, 1), border);
            sb.Draw(pixel, new Rectangle(r.X, r.Bottom - 1, r.Width, 1), border * 0.65f);
            sb.Draw(pixel, new Rectangle(r.X, r.Y, 1, r.Height), border * 0.85f);
            sb.Draw(pixel, new Rectangle(r.Right - 1, r.Y, 1, r.Height), border * 0.85f);
        }

        private static void DrawVerticalGauge(SpriteBatch sb, Texture2D pixel, Rectangle r, float frac, Color bright, Color dark)
        {
            frac = MathHelper.Clamp(frac, 0f, 1f);
            DrawMetallicBox(sb, pixel, r, new Color(18, 16, 22), new Color(156, 128, 76));
            int innerH = r.Height - 2;
            int fillH = Math.Max(0, (int)(innerH * frac));
            if (fillH > 0)
            {
                int fy = r.Bottom - 1 - fillH;
                sb.Draw(pixel, new Rectangle(r.X + 1, fy, r.Width - 2, fillH), dark);
                sb.Draw(pixel, new Rectangle(r.X + 2, fy, Math.Max(1, (r.Width - 4) / 2), fillH), bright);
            }
        }

        private static void DrawCenteredText(SpriteBatch sb, SpriteFont font, string text, Rectangle r, float maxScale, Color color)
        {
            var sz = font.MeasureString(text);
            float sc = MathF.Min(maxScale, (r.Width - 6f) / MathF.Max(1f, sz.X));
            var pos = new Vector2(r.X + (r.Width - sz.X * sc) / 2f, r.Y + (r.Height - sz.Y * sc) / 2f);
            sb.DrawString(font, text, pos + Vector2.One, Color.Black * 0.92f, 0f, Vector2.Zero, sc, SpriteEffects.None, 0f);
            sb.DrawString(font, text, pos, color, 0f, Vector2.Zero, sc, SpriteEffects.None, 0f);
        }

        private static Rectangle Shrink(Rectangle r, int amount)
            => new Rectangle(r.X + amount, r.Y + amount, Math.Max(1, r.Width - amount * 2), Math.Max(1, r.Height - amount * 2));
    }
}
'''

with open("Client.Main/Controls/UI/Game/Hud/Classic/BottomBarControl.cs", "w", encoding="utf-8") as f:
    f.write(bottom_bar_hybrid_cs)

# 15c. Enable Modern Ornate frames + Golden Zen Coin on Inventory, Vault & NPC Shop
#      while keeping 100% of v3.7 Mobile 1-Tap Inspector, Double-Tap Equip/Use, Valuable Drop Guard & Direct Potion Drop!
with open("Client.Main/Controls/UI/Game/Inventory/InventoryControl.cs", "r", encoding="utf-8") as f:
    inv_src = f.read()

assert "private static bool IsSeason6 => UiThemeManager.CurrentId == UiThemeId.Season6;" in inv_src
inv_src = inv_src.replace(
    "private static bool IsSeason6 => UiThemeManager.CurrentId == UiThemeId.Season6;",
    "private static bool IsSeason6 => false; // Hybrid v3.8: Gorgeous Modern Ornate Inventory & Zen Coin!",
    1,
)

# Always run responsive mobile auto-scale & right-dock positioning in InventoryControl.Show()!
old_show_branch = """            if (IsSeason6)
            {
                ControlSize = new Point(WINDOW_WIDTH, WINDOW_HEIGHT);
                ViewSize = ControlSize;
                int vw = Math.Max(WINDOW_WIDTH, UiScaler.VirtualSize.X);
                int vh = Math.Max(WINDOW_HEIGHT, UiScaler.VirtualSize.Y);
                int availH = Math.Max(420, vh - 116); // clear 38px top bar + 70px bottom bar
                Scale = Math.Clamp(availH / (float)WINDOW_HEIGHT, 0.72f, 0.85f);
                Align = ControlAlign.None;
                int dispW = (int)MathF.Round(WINDOW_WIDTH * Scale);
                int dispH = (int)MathF.Round(WINDOW_HEIGHT * Scale);
                X = Math.Clamp(vw - dispW - 14, 8, Math.Max(8, vw - dispW - 8));
                Y = Math.Clamp(42 + (availH - dispH) / 2, 42, Math.Max(42, vh - 74 - dispH));
            }
            else
            {
                ForceAlignNow();
                Align = ControlAlign.None;
            }"""
new_show_branch = """            {
                ControlSize = new Point(WINDOW_WIDTH, WINDOW_HEIGHT);
                ViewSize = ControlSize;
                int vw = Math.Max(WINDOW_WIDTH, UiScaler.VirtualSize.X);
                int vh = Math.Max(WINDOW_HEIGHT, UiScaler.VirtualSize.Y);
                int availH = Math.Max(420, vh - 122); // clear 40px top bar + 72px bottom bar
                Scale = Math.Clamp(availH / (float)WINDOW_HEIGHT, 0.68f, 0.88f);
                Align = ControlAlign.None;
                int dispW = (int)MathF.Round(WINDOW_WIDTH * Scale);
                int dispH = (int)MathF.Round(WINDOW_HEIGHT * Scale);
                X = Math.Clamp(vw - dispW - 14, 8, Math.Max(8, vw - dispW - 8));
                Y = Math.Clamp(44 + (availH - dispH) / 2, 44, Math.Max(44, vh - 76 - dispH));
            }"""
assert old_show_branch in inv_src, "InventoryControl Show branch not found"
inv_src = inv_src.replace(old_show_branch, new_show_branch, 1)

# Keep v3.7 1-tap Mobile Inspector active in Hybrid Ornate Inventory!
inv_src = inv_src.replace(
    """                        // Mobile Classic: 1-tap opens full Info + Quick-Action Panel (Equip / Use / Move / Drop); double-tap equips/uses!
                        if (IsSeason6)""",
    """                        // Mobile Hybrid: 1-tap opens full Info + Quick-Action Panel (Equip / Use / Move / Drop); double-tap equips/uses!
                        if (true)""",
    1,
)
inv_src = inv_src.replace(
    """                            // Mobile Classic: 1-tap equipped item opens full Info + THÁO ĐỒ / DI CHUYỂN / VỨT ĐỒ!
                            if (IsSeason6)""",
    """                            // Mobile Hybrid: 1-tap equipped item opens full Info + THÁO ĐỒ / DI CHUYỂN / VỨT ĐỒ!
                            if (true)""",
    1,
)

with open("Client.Main/Controls/UI/Game/Inventory/InventoryControl.cs", "w", encoding="utf-8") as f:
    f.write(inv_src)

# VaultControl & NpcShopControl -> Use Modern Ornate frames & golden Zen Coin!
for rel_ctrl in [
    "Client.Main/Controls/UI/Game/Vault/VaultControl.cs",
    "Client.Main/Controls/UI/Game/NpcShop/NpcShopControl.cs",
]:
    with open(rel_ctrl, "r", encoding="utf-8") as f:
        csrc = f.read()
    assert "private static bool IsSeason6 => UiThemeManager.CurrentId == UiThemeId.Season6;" in csrc, f"IsSeason6 not found in {rel_ctrl}"
    csrc = csrc.replace(
        "private static bool IsSeason6 => UiThemeManager.CurrentId == UiThemeId.Season6;",
        "private static bool IsSeason6 => false; // Hybrid v3.8: Ornate Frame & Golden Zen Coin!",
        1,
    )
    with open(rel_ctrl, "w", encoding="utf-8") as f:
        f.write(csrc)

# 15d. Upgrade Mobile Stats (+Điểm), Mobile Map Warp (with Ornate Zen Coin!), & Mobile Item Inspector to Ornate frames!
# 15d-1: CharacterInfoWindowControl.MobileClassic.cs
with open("Client.Main/Controls/UI/Game/Character/CharacterInfoWindowControl.MobileClassic.cs", "r", encoding="utf-8") as f:
    ci_mob = f.read()
ci_mob = ci_mob.replace("using Client.Main.Controls.UI.Common;", "using Client.Main.Controls.UI.Common;\nusing Client.Main.Controls.UI.Ornate;", 1)
ci_mob = ci_mob.replace(
    """            // Outer dark metallic panel frame with double bronze/gold border
            var panelRect = new Rectangle(ox, oy, MobilePanelW, MobilePanelH);
            sb.Draw(pixel, new Rectangle(ox - 2, oy - 2, MobilePanelW + 4, MobilePanelH + 4), Color.Black * (0.55f * a));
            DrawMobileBox(sb, pixel, panelRect, new Color(16, 14, 20) * (0.97f * a), new Color(172, 134, 72) * a);
            DrawMobileBox(sb, pixel, new Rectangle(ox + 2, oy + 2, MobilePanelW - 4, MobilePanelH - 4), Color.Transparent, new Color(68, 52, 30) * (0.85f * a));""",
    """            // Ornate Modern gold-cornered window frame!
            var panelRect = new Rectangle(ox, oy, MobilePanelW, MobilePanelH);
            OrnateDraw.Window(sb, panelRect, a);""",
    1,
)
ci_mob = ci_mob.replace(
    """            // Close X Button
            var closeR = _mobilePressedTarget == 0 ? ShrinkMobileRect(_mobileCloseRect, 1) : _mobileCloseRect;
            DrawMobileBox(sb, pixel, closeR, new Color(138, 34, 34) * a, new Color(236, 152, 128) * a);
            DrawMobileTextCenter(sb, font, "X", closeR, 0.72f, Color.White * a);""",
    """            // Ornate Close Button
            OrnateWidgets.CloseButton(sb, _mobileCloseRect, _mobilePressedTarget == 0, a);""",
    1,
)
with open("Client.Main/Controls/UI/Game/Character/CharacterInfoWindowControl.MobileClassic.cs", "w", encoding="utf-8") as f:
    f.write(ci_mob)

# 15d-2: MoveCommandWindow.MobileClassic.cs (Ornate Window + TitlePlaque + Golden Zen Coin Field!)
with open("Client.Main/Controls/UI/Game/MoveCommandWindow.MobileClassic.cs", "r", encoding="utf-8") as f:
    mc_mob = f.read()
mc_mob = mc_mob.replace("using Client.Main.Data;", "using Client.Main.Controls.UI.Ornate;\nusing Client.Main.Data;", 1)
mc_mob = mc_mob.replace(
    """                // Outer frame
                var panel = new Rectangle(ox, oy, MobileMapW, MobileMapH);
                sb.Draw(pixel, new Rectangle(ox - 2, oy - 2, MobileMapW + 4, MobileMapH + 4), Color.Black * (0.6f * a));
                DrawMapBox(sb, pixel, panel, new Color(15, 14, 20) * (0.97f * a), new Color(176, 138, 74) * a);

                // Title bar
                var titleBar = new Rectangle(ox + 2, oy + 2, MobileMapW - 4, MobileMapHeaderH - 2);
                sb.Draw(pixel, titleBar, new Color(34, 24, 18) * a);
                sb.Draw(pixel, new Rectangle(titleBar.X, titleBar.Y, titleBar.Width, 2), new Color(224, 178, 86) * a);
                sb.Draw(pixel, new Rectangle(titleBar.X, titleBar.Bottom - 1, titleBar.Width, 1), new Color(150, 118, 62) * a);
                DrawMapTextLeft(sb, font, "DỊCH CHUYỂN BẢN ĐỒ", new Rectangle(ox + 16, oy + 4, MobileMapW - 80, MobileMapHeaderH - 6), 0.74f, new Color(255, 224, 136) * a);

                // Close X button
                DrawMapBox(sb, pixel, _mmCloseRect, (_mobileMapPressedId == 0 ? new Color(172, 42, 42) : new Color(138, 32, 32)) * a, new Color(240, 152, 130) * a);
                DrawMapTextCenter(sb, font, "X", _mmCloseRect, 0.72f, Color.White * a);""",
    """                // Ornate Modern Frame + Carved Title Plaque + Ornate Close Button!
                var panel = new Rectangle(ox, oy, MobileMapW, MobileMapH);
                OrnateDraw.Window(sb, panel, a);
                OrnateDraw.TitlePlaque(sb, "Dịch Chuyển Bản Đồ", panel.Center.X, panel.Y + 6, 38, a);
                OrnateWidgets.CloseButton(sb, _mmCloseRect, _mobileMapPressedId == 0, a);""",
    1,
)
mc_mob = mc_mob.replace(
    """                string midInfo = $"Trang {curPage}/{totalPages}  •  Zen: {myZen:N0}";
                DrawMapTextCenter(sb, font, midInfo, new Rectangle(_mmPrevBtnRect.Right + 6, _mmPrevBtnRect.Y, _mmNextBtnRect.X - _mmPrevBtnRect.Right - 12, _mmPrevBtnRect.Height), 0.54f, new Color(246, 214, 126) * a);""",
    """                var zenRect = new Rectangle(_mmPrevBtnRect.Right + 8, _mmPrevBtnRect.Y + 2, _mmNextBtnRect.X - _mmPrevBtnRect.Right - 16, _mmPrevBtnRect.Height - 4);
                OrnateItemUi.ZenField(sb, zenRect, myZen, a, $"{curPage}/{totalPages}");""",
    1,
)
with open("Client.Main/Controls/UI/Game/MoveCommandWindow.MobileClassic.cs", "w", encoding="utf-8") as f:
    f.write(mc_mob)

# 15d-3: InventoryControl.MobileTouch.cs (Ornate Window Frame + Ornate Close + Ornate Buttons!)
with open("Client.Main/Controls/UI/Game/Inventory/InventoryControl.MobileTouch.cs", "r", encoding="utf-8") as f:
    inv_mob = f.read()
inv_mob = inv_mob.replace("using Client.Main.Controls.UI.Game.Common;", "using Client.Main.Controls.UI.Game.Common;\nusing Client.Main.Controls.UI.Ornate;", 1)
inv_mob = inv_mob.replace(
    """            // Draw outer frame
            sb.Draw(pixel, new Rectangle(px - 2, py - 2, panelW + 4, panelH + 4), Color.Black * 0.65f);
            Color borderCol = item.Details.IsExcellent ? new Color(96, 232, 132)
                            : item.Details.IsAncient ? new Color(102, 192, 255)
                            : new Color(196, 154, 78);
            DrawMobileInvBox(sb, pixel, _mobileInspectorRect, new Color(14, 13, 19) * 0.97f, borderCol);

            // Header bar
            var hdr = new Rectangle(px + 2, py + 2, panelW - 4, headerH - 2);
            sb.Draw(pixel, hdr, new Color(32, 24, 18));
            sb.Draw(pixel, new Rectangle(hdr.X, hdr.Bottom - 1, hdr.Width, 1), borderCol * 0.8f);
            DrawMobileInvText(sb, _font, "THÔNG TIN VẬT PHẨM", new Rectangle(px + 12, py + 2, panelW - 56, headerH - 2), 0.60f, new Color(255, 224, 138), centered: false);

            // Close X
            DrawMobileInvBox(sb, pixel, _mobileInspectorCloseRect, new Color(138, 32, 32), new Color(240, 152, 130));
            DrawMobileInvText(sb, _font, "X", _mobileInspectorCloseRect, 0.62f, Color.White, centered: true);""",
    """            // Draw Ornate Modern Window Frame + Ornate Close Button!
            Color borderCol = item.Details.IsExcellent ? new Color(96, 232, 132)
                            : item.Details.IsAncient ? new Color(102, 192, 255)
                            : new Color(196, 154, 78);
            OrnateDraw.Window(sb, _mobileInspectorRect, 1f);
            sb.Draw(pixel, new Rectangle(px + 12, py + headerH - 2, panelW - 24, 1), borderCol * 0.65f);
            DrawMobileInvText(sb, _font, "THÔNG TIN VẬT PHẨM", new Rectangle(px + 14, py + 4, panelW - 56, headerH - 4), 0.60f, new Color(255, 224, 138), centered: false);
            OrnateWidgets.CloseButton(sb, _mobileInspectorCloseRect, _mobileInspectorPressedBtn == 999, 1f);""",
    1,
)
with open("Client.Main/Controls/UI/Game/Inventory/InventoryControl.MobileTouch.cs", "w", encoding="utf-8") as f:
    f.write(inv_mob)

print("[v3.8] Applied Hybrid Classic x Modern Ornate Edition across HUD, Orbs, Icons, Inventory, Vault, Shop, Stats & Map Warp!")


# ------------------------------------------------------------------
# 16. MU Phuong Hoang v3.9 — Classic MU Centered Item Tooltip (All Lines) + 3-Tap Action Menu
# ------------------------------------------------------------------
mobile_inv_v39_cs = r'''using System;
using System.Collections.Generic;
using System.Threading.Tasks;
using Client.Main.Controllers;
using Client.Main.Controls.UI;
using Client.Main.Controls.UI.Game.Common;
using Client.Main.Controls.UI.Ornate;
using Client.Main.Core.Utilities;
using Client.Main.Graphics;
using Client.Main.Helpers;
using Client.Main.Models;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using Microsoft.Xna.Framework.Input;
using Microsoft.Xna.Framework.Input.Touch;

namespace Client.Main.Controls.UI.Game.Inventory
{
    public partial class InventoryControl
    {
        private InventoryItem _mobileSelectedItem;
        private int _mobileSelectedEquipSlot = -1; // >=0 if equipped, -1 if in inventory grid
        private int _mobileTapCount;
        private bool _mobileShowActions;
        private DateTime _mobileLastTapTime = DateTime.MinValue;
        private InventoryItem _mobileLastTapItem;

        private bool _mobileInspectorTouchWasDown;
        private int _mobileInspectorPressedBtn = -1;
        private Rectangle _mobileInspectorRect;
        private Rectangle _mobileInspectorCloseRect;
        private readonly List<(Rectangle Rect, string Id, string Label, Color Tint, Color TextColor, bool Primary)> _mobileActionButtons = new();

        private void ClearMobileSelection()
        {
            _mobileSelectedItem = null;
            _mobileSelectedEquipSlot = -1;
            _mobileTapCount = 0;
            _mobileShowActions = false;
            _mobileLastTapItem = null;
            _mobileActionButtons.Clear();
            _mobileInspectorRect = Rectangle.Empty;
        }

        /// <summary>
        /// Checks whether an item is considered valuable and requires confirmation before dropping on the ground.
        /// </summary>
        public static bool IsValuableItem(InventoryItem item)
        {
            if (item?.Definition == null)
                return false;

            var def = item.Definition;
            var det = item.Details;

            if (det.IsExcellent || det.ExcellentFlags > 0 || det.IsAncient || det.HasLuck || det.HasSkill)
                return true;
            if (det.Level >= 4 || item.Level >= 4 || det.SocketCount > 0 || det.OptionLevel >= 2)
                return true;
            if (def.IsJewel() || def.IsUpgradeJewel())
                return true;

            int g = def.Group;
            int id = def.Id;
            if (g == 12 && ((id >= 0 && id <= 6) || id == 15 || id == 30 || id == 31 ||
                            (id >= 36 && id <= 43) || id == 49 || id == 50 || (id >= 130 && id <= 143)))
                return true;
            if (g == 13 && (id == 3 || id == 4 || id == 5 || id == 14 || id == 18 || id == 29 ||
                            id == 30 || id == 37 || id == 51 || id == 52 || id == 53))
                return true;
            if (g == 14 && (id == 11 || id == 13 || id == 14 || id == 16 || id == 19 ||
                            id == 22 || id == 31 || (id >= 41 && id <= 44)))
                return true;

            return false;
        }

        private static string FormatValuableItemName(InventoryItem item)
        {
            string baseName = item?.Definition?.Name ?? "Vật phẩm";
            int lv = Math.Max(item?.Level ?? 0, item?.Details.Level ?? 0);
            string prefix = string.Empty;
            if (item != null && item.Details.IsAncient) prefix = "Thần ";
            else if (item != null && item.Details.IsExcellent) prefix = "Hoàn Hảo ";
            return lv > 0 ? $"{prefix}{baseName} +{lv}" : $"{prefix}{baseName}";
        }

        private void ExecuteDropItemToGround(byte slotIndex, byte tileX, byte tileY)
        {
            if (_networkManager == null)
                return;

            _ = Task.Run(async () =>
            {
                var svc = _networkManager.GetCharacterService();
                await svc.SendDropItemRequestAsync(tileX, tileY, slotIndex);
                await Task.Delay(1200);
                var state = _networkManager?.GetCharacterState();
                if (state != null && state.HasInventoryItem(slotIndex))
                {
                    MuGame.ScheduleOnMainThread(() => state.RaiseInventoryChanged());
                }
            });
        }

        private void RequestDropItemWithConfirm(InventoryItem item, byte slotIndex, byte tileX, byte tileY, bool wasPickedUp)
        {
            if (item == null || _networkManager == null)
                return;

            if (IsValuableItem(item))
            {
                if (wasPickedUp)
                    RestorePickedItemToOriginalLocation();
                ClearMobileSelection();

                string displayName = FormatValuableItemName(item);
                RequestDialog.Show(
                    $"Bạn có chắc chắn muốn vứt\n[{displayName}]\nxuống đất không?\n(Vật phẩm quý giá có thể bị mất!)",
                    onAccept: () => ExecuteDropItemToGround(slotIndex, tileX, tileY),
                    onReject: null,
                    acceptText: "Vứt đồ",
                    rejectText: "Giữ lại");
                return;
            }

            if (wasPickedUp)
                ReleasePickedItem();
            ClearMobileSelection();
            ExecuteDropItemToGround(slotIndex, tileX, tileY);
        }

        private int ResolveEquipSlotForItem(InventoryItem item)
        {
            var def = item?.Definition;
            if (def == null) return -1;
            int g = def.Group;
            int id = def.Id;

            if (g >= 0 && g <= 3)
            {
                if (def.TwoHanded) return 0;
                if (!_equippedItems.ContainsKey(0)) return 0;
                if (!_equippedItems.ContainsKey(1)) return 1;
                return 0;
            }
            if (g == 4)
            {
                if (id == 7 || id == 15) return 1;
                if (!_equippedItems.ContainsKey(1)) return 1;
                return 0;
            }
            if (g == 5)
            {
                if (def.TwoHanded) return 0;
                return !_equippedItems.ContainsKey(0) ? 0 : 1;
            }
            if (g == 6) return 1;
            if (g == 7) return 2;
            if (g == 8) return 3;
            if (g == 9) return 4;
            if (g == 10) return 5;
            if (g == 11) return 6;
            if (g == 12 && ((id >= 0 && id <= 6) || (id >= 36 && id <= 43) || id == 49 || id == 50 || (id >= 130 && id <= 135)))
                return 7;
            if (g == 13)
            {
                if (id == 30) return 7;
                if (id <= 5 || id == 37 || id == 64 || id == 65 || id == 67 || id == 80 || id == 106 || id == 123)
                    return 8;
                if (id == 12 || id == 13 || (id >= 25 && id <= 28) || id == 38)
                    return 9;
                if (id == 8 || id == 9 || id == 10 || (id >= 20 && id <= 24) || (id >= 39 && id <= 42) || id == 68 || id == 76 || id == 122)
                    return !_equippedItems.ContainsKey(10) ? 10 : (!_equippedItems.ContainsKey(11) ? 11 : 10);
            }
            return -1;
        }

        private bool IsQuickUsableItem(InventoryItem item)
        {
            var def = item?.Definition;
            if (def == null) return false;
            if (def.IsUpgradeJewel()) return false;
            if (def.IsConsumable()) return true;
            if (def.Group == 12 && ((def.Id >= 7 && def.Id <= 24) || def.Id == 35 || def.Id == 44 || def.Id == 48)) return true;
            if (def.Group == 13 && (def.Id == 15 || def.Id == 18 || def.Id == 29 || def.Id == 51)) return true;
            if (def.Group == 14 && (def.Id <= 11 || def.Id == 19 || (def.Id >= 32 && def.Id <= 40))) return true;
            if (def.Group == 15) return true;
            return false;
        }

        private Point FindFreeBagSlot(int width, int height)
        {
            for (int y = 0; y <= Rows - height; y++)
            {
                for (int x = 0; x <= Columns - width; x++)
                {
                    bool fits = true;
                    for (int dy = 0; dy < height && fits; dy++)
                    {
                        for (int dx = 0; dx < width; dx++)
                        {
                            if (_itemGrid[x + dx, y + dy] != null)
                            {
                                fits = false;
                                break;
                            }
                        }
                    }
                    if (fits) return new Point(x, y);
                }
            }
            return new Point(-1, -1);
        }

        private bool TryAutoEquipMobileItem(InventoryItem item)
        {
            if (item == null || _networkManager == null) return false;
            int targetSlot = ResolveEquipSlotForItem(item);
            if (targetSlot < 0) return false;

            if (_equippedItems.ContainsKey((byte)targetSlot))
            {
                MessageWindow.Show("Ô trang bị đang có đồ.\nHãy chạm 3 lần vào món đang mặc và chọn THÁO ĐỒ trước.");
                return false;
            }

            byte fromSlot = (byte)(InventorySlotOffsetConstant + (item.GridPosition.Y * Columns) + item.GridPosition.X);
            byte toSlot = (byte)targetSlot;

            RemoveItemFromGrid(item);
            _items.Remove(item);
            _equippedItems[toSlot] = item;

            var svc = _networkManager.GetCharacterService();
            var version = _networkManager.TargetVersion;
            var raw = item.RawData ?? Array.Empty<byte>();
            var state = _networkManager.GetCharacterState();
            state.StashPendingInventoryMove(fromSlot, toSlot);
            _ = Task.Run(async () =>
            {
                await svc.SendItemMoveRequestAsync(fromSlot, toSlot, version, raw);
                await Task.Delay(1200);
                if (_networkManager != null && state.IsInventoryMovePending(fromSlot, toSlot))
                {
                    MuGame.ScheduleOnMainThread(() => state.RaiseInventoryChanged());
                }
            });

            SoundController.Instance.PlayBuffer("Sound/iButtonClick.wav");
            ClearMobileSelection();
            return true;
        }

        private bool TryAutoUnequipMobileItem(InventoryItem item, int equipSlot)
        {
            if (item?.Definition == null || equipSlot < 0 || _networkManager == null) return false;

            Point freePos = FindFreeBagSlot(item.Definition.Width, item.Definition.Height);
            if (freePos.X < 0)
            {
                MessageWindow.Show("Túi đồ không còn đủ ô trống để tháo trang bị này.");
                return false;
            }

            byte fromSlot = (byte)equipSlot;
            byte toSlot = (byte)(InventorySlotOffsetConstant + (freePos.Y * Columns) + freePos.X);

            _equippedItems.Remove(fromSlot);
            item.GridPosition = freePos;
            AddItem(item);

            var svc = _networkManager.GetCharacterService();
            var version = _networkManager.TargetVersion;
            var raw = item.RawData ?? Array.Empty<byte>();
            var state = _networkManager.GetCharacterState();
            state.StashPendingInventoryMove(fromSlot, toSlot);
            _ = Task.Run(async () =>
            {
                await svc.SendItemMoveRequestAsync(fromSlot, toSlot, version, raw);
                await Task.Delay(1200);
                if (_networkManager != null && state.IsInventoryMovePending(fromSlot, toSlot))
                {
                    MuGame.ScheduleOnMainThread(() => state.RaiseInventoryChanged());
                }
            });

            SoundController.Instance.PlayBuffer("Sound/iButtonClick.wav");
            ClearMobileSelection();
            return true;
        }

        private bool TryUseMobileItem(InventoryItem item)
        {
            if (item == null || _networkManager == null) return false;

            if (TryUseEventTicket(item) || TryUseFruit(item))
            {
                ClearMobileSelection();
                return true;
            }

            if (item.Definition?.IsUpgradeJewel() == true)
                return false;

            byte itemSlot = (byte)(InventorySlotOffsetConstant + (item.GridPosition.Y * Columns) + item.GridPosition.X);
            string nm = item.Definition?.Name?.ToLowerInvariant() ?? string.Empty;
            SoundController.Instance.PlayBuffer(nm.Contains("apple") || nm.Contains("táo") ? "Sound/pEatApple.wav" : "Sound/pDrink.wav");

            var svc = _networkManager.GetCharacterService();
            _ = Task.Run(async () =>
            {
                await svc.SendConsumeItemRequestAsync(itemSlot);
                await Task.Delay(300);
                var state = _networkManager?.GetCharacterState();
                if (state != null)
                {
                    MuGame.ScheduleOnMainThread(() => state.RaiseInventoryChanged());
                }
            });

            ClearMobileSelection();
            return true;
        }

        private void PickUpMobileSelectedItem()
        {
            if (_mobileSelectedItem == null) return;
            var item = _mobileSelectedItem;
            int eqSlot = _mobileSelectedEquipSlot;
            ClearMobileSelection();

            if (eqSlot >= 0)
            {
                if (_equippedItems.Remove((byte)eqSlot))
                {
                    _pickedItemRenderer.PickUpItem(item);
                    _pickedFromEquipSlot = eqSlot;
                    _pickedItemOriginalGrid = new Point(-1, -1);
                    _pickedAtMousePos = ToLayout(MuGame.Instance.UiMouseState.Position);
                    _itemDragMoved = false;
                }
            }
            else
            {
                _pickedItemRenderer.PickUpItem(item);
                _pickedItemOriginalGrid = item.GridPosition;
                _pickedFromEquipSlot = -1;
                _pickedAtMousePos = ToLayout(MuGame.Instance.UiMouseState.Position);
                _itemDragMoved = false;
                RemoveItemFromGrid(item);
                _items.Remove(item);
            }
            SoundController.Instance.PlayBuffer("Sound/iButtonClick.wav");
        }

        /// <summary>
        /// Tap 1: Show clean MU-classic centered item tooltip (all lines, no bottom action buttons).
        /// Tap 2: Keep tooltip open & count towards triple-tap.
        /// Tap 3 (on same item): Reveal the bottom Ornate action menu (Mặc/Tháo/Dùng/Di chuyển/Vứt...).
        /// </summary>
        private void OnMobileItemTapped(InventoryItem item, int equipSlot)
        {
            if (item == null) return;

            DateTime now = DateTime.Now;
            bool sameItem = (_mobileSelectedItem == item && _mobileSelectedEquipSlot == equipSlot);
            if (sameItem && (now - _mobileLastTapTime).TotalMilliseconds <= 1400)
            {
                _mobileTapCount++;
                if (_mobileTapCount >= 3)
                {
                    _mobileShowActions = true;
                }
            }
            else
            {
                _mobileSelectedItem = item;
                _mobileSelectedEquipSlot = equipSlot;
                _mobileTapCount = 1;
                _mobileShowActions = false;
            }

            _mobileLastTapItem = item;
            _mobileLastTapTime = now;
            SoundController.Instance.PlayBuffer("Sound/iButtonClick.wav");
        }

        private bool HandleMobileInspectorInput()
        {
            if (_mobileSelectedItem == null || _pickedItemRenderer.Item != null)
                return false;

            if (_mobileSelectedEquipSlot >= 0)
            {
                if (!_equippedItems.TryGetValue((byte)_mobileSelectedEquipSlot, out var curEq) || curEq != _mobileSelectedItem)
                {
                    ClearMobileSelection();
                    return false;
                }
            }
            else if (!_items.Contains(_mobileSelectedItem))
            {
                ClearMobileSelection();
                return false;
            }

            if (_mobileInspectorRect.Width <= 0)
                return false;

            Point pt = Point.Zero;
            bool isDown = false;
            bool justPressed = false;

            var touches = MuGame.Instance.Touch;
            if (touches.Count > 0)
            {
                for (int i = 0; i < touches.Count; i++)
                {
                    var t = touches[i];
                    if (t.State == TouchLocationState.Pressed || t.State == TouchLocationState.Moved)
                    {
                        var vp = UiScaler.ToVirtual(t.Position);
                        var p = new Point((int)vp.X, (int)vp.Y);
                        if (_mobileInspectorRect.Contains(p))
                        {
                            pt = p;
                            isDown = true;
                            if (t.State == TouchLocationState.Pressed && !_mobileInspectorTouchWasDown)
                                justPressed = true;
                            break;
                        }
                    }
                }
                _mobileInspectorTouchWasDown = isDown;
            }
            else
            {
                _mobileInspectorTouchWasDown = false;
                var mouse = MuGame.Instance.UiMouseState;
                var prev = MuGame.Instance.PrevUiMouseState;
                if (_mobileInspectorRect.Contains(mouse.Position))
                {
                    isDown = mouse.LeftButton == ButtonState.Pressed;
                    justPressed = isDown && prev.LeftButton == ButtonState.Released;
                    pt = mouse.Position;
                }
            }

            _mobileInspectorPressedBtn = -1;
            if (!isDown)
                return false;

            Scene?.SetMouseInputConsumed();

            if (_mobileInspectorCloseRect.Contains(pt))
            {
                _mobileInspectorPressedBtn = 999;
                if (justPressed) ClearMobileSelection();
                return true;
            }

            if (_mobileShowActions)
            {
                for (int i = 0; i < _mobileActionButtons.Count; i++)
                {
                    if (_mobileActionButtons[i].Rect.Contains(pt))
                    {
                        _mobileInspectorPressedBtn = i;
                        if (justPressed)
                            ExecuteMobileAction(_mobileActionButtons[i].Id);
                        return true;
                    }
                }
            }

            return true;
        }

        private void ExecuteMobileAction(string actionId)
        {
            var item = _mobileSelectedItem;
            int eqSlot = _mobileSelectedEquipSlot;
            if (item == null) return;

            switch (actionId)
            {
                case "equip":
                    TryAutoEquipMobileItem(item);
                    break;
                case "unequip":
                    TryAutoUnequipMobileItem(item, eqSlot);
                    break;
                case "use":
                    TryUseMobileItem(item);
                    break;
                case "quickslot":
                    if (Scene is Client.Main.Scenes.GameScene gs && gs.ClassicBottomBar != null && item.Definition != null)
                    {
                        int id = item.Definition.Id;
                        int slotIdx = (item.Definition.Group == 14 && (id >= 0 && id <= 3)) ? 0
                                    : (item.Definition.Group == 14 && (id >= 4 && id <= 6)) ? 1 : 2;
                        gs.ClassicBottomBar.AssignConsumableToSlot(slotIdx, item.Definition);
                        ClearMobileSelection();
                    }
                    break;
                case "sell":
                    if (NpcShopControl.IsOpen && _networkManager != null && eqSlot < 0)
                    {
                        byte sellSlot = (byte)(InventorySlotOffsetConstant + (item.GridPosition.Y * Columns) + item.GridPosition.X);
                        var svc = _networkManager.GetCharacterService();
                        _ = Task.Run(async () =>
                        {
                            await svc.SendSellItemToNpcRequestAsync(sellSlot);
                            await Task.Delay(500);
                            var st = _networkManager?.GetCharacterState();
                            if (st != null) MuGame.ScheduleOnMainThread(() => st.RaiseInventoryChanged());
                        });
                        SoundController.Instance.PlayBuffer("Sound/iButtonClick.wav");
                        ClearMobileSelection();
                    }
                    break;
                case "move":
                    PickUpMobileSelectedItem();
                    break;
                case "drop":
                    byte slotIdxDrop = eqSlot >= 0
                        ? (byte)eqSlot
                        : (byte)(InventorySlotOffsetConstant + (item.GridPosition.Y * Columns) + item.GridPosition.X);
                    var stHero = _networkManager?.GetCharacterState();
                    byte tx = stHero?.PositionX ?? 125;
                    byte ty = stHero?.PositionY ?? 125;
                    RequestDropItemWithConfirm(item, slotIdxDrop, tx, ty, wasPickedUp: false);
                    break;
            }
        }

        private void DrawMobileInspectorPanel(SpriteBatch sb)
        {
            if (_mobileSelectedItem == null || _pickedItemRenderer.Item != null)
            {
                _mobileInspectorRect = Rectangle.Empty;
                return;
            }

            var pixel = GraphicsManager.Instance?.Pixel;
            if (pixel == null) return;

            var item = _mobileSelectedItem;
            var tooltipContext = new Core.Utilities.ItemTooltip.ItemTooltipContext
            {
                Type = Core.Utilities.ItemTooltip.ItemTooltipType.Inventory,
                NpcShopOpen = NpcShopControl.IsOpen,
                PetInfo = GetPetInfo(item)
            };
            var lines = ItemUiHelper.BuildTooltipLines(item, tooltipContext);
            if (lines.Count == 0)
            {
                _mobileInspectorRect = Rectangle.Empty;
                return;
            }

            // Build contextual buttons ONLY when user triple-tapped the item!
            var pendingBtns = new List<(string Id, string Label, Color Tint, Color Txt, bool Primary)>();
            if (_mobileShowActions)
            {
                if (_mobileSelectedEquipSlot >= 0)
                {
                    pendingBtns.Add(("unequip", "Tháo đồ", new Color(115, 225, 145), new Color(210, 255, 222), true));
                }
                else
                {
                    if (ResolveEquipSlotForItem(item) >= 0)
                        pendingBtns.Add(("equip", "Mặc đồ", new Color(115, 225, 145), new Color(210, 255, 222), true));
                    if (IsQuickUsableItem(item))
                        pendingBtns.Add(("use", "Sử dụng", new Color(125, 195, 255), new Color(220, 240, 255), true));
                    if (Client.Main.Controls.UI.Game.Hud.BottomBarControl.IsAcceptableQuickSlotItem(item.Definition))
                        pendingBtns.Add(("quickslot", "Gắn ô nhanh", new Color(255, 212, 118), new Color(255, 238, 196), false));
                    if (NpcShopControl.IsOpen)
                        pendingBtns.Add(("sell", "Bán shop", new Color(255, 198, 108), new Color(255, 232, 185), false));
                }
                pendingBtns.Add(("move", "Di chuyển", new Color(242, 212, 140), new Color(255, 236, 186), false));
                pendingBtns.Add(("drop", "Vứt đồ", new Color(245, 130, 125), new Color(255, 212, 210), false));
            }

            int maxAvailH = Math.Max(320, UiScaler.VirtualSize.Y - 120);
            int btnRows = _mobileShowActions ? (pendingBtns.Count + 1) / 2 : 0;
            int btnH = 29;
            int btnGapY = 5;
            int footerH = _mobileShowActions ? (btnRows * (btnH + btnGapY) + 12) : 20;

            // Count non-empty vs blank separator rows so we size font crisply to show ALL lines with ZERO truncation!
            int textRowCount = 0;
            int blankRowCount = 0;
            for (int i = 0; i < lines.Count; i++)
            {
                var (lt, _) = lines[i];
                if (string.IsNullOrWhiteSpace(lt)) blankRowCount++;
                else textRowCount++;
            }

            // Pick authentic classic MU crisp font sizes (13f title, 11.5f body -> scales down smoothly only if 28+ lines!)
            float titleSize = 13f;
            float bodySize = 11.5f;
            int titleRowH = 20;
            int bodyRowH = 16;
            int blankGapH = 6;
            int topPad = 14;
            int bottomPad = 12;

            int calcTotalTextH() => titleRowH + 4 + Math.Max(0, textRowCount - 1) * bodyRowH + blankRowCount * blankGapH;
            int maxTextAreaH = Math.Max(140, maxAvailH - topPad - bottomPad - footerH);

            while (calcTotalTextH() > maxTextAreaH && bodyRowH > 12)
            {
                bodyRowH--;
                bodySize = MathF.Max(9.5f, bodySize - 0.5f);
                titleRowH = Math.Max(16, titleRowH - 1);
                titleSize = MathF.Max(11f, titleSize - 0.5f);
                blankGapH = Math.Max(3, blankGapH - 1);
            }

            // Measure widest line to size panel width naturally (sleek classic MU proportion!)
            float widest = 190f;
            for (int i = 0; i < lines.Count; i++)
            {
                var (t, _) = lines[i];
                if (string.IsNullOrWhiteSpace(t)) continue;
                float sz = i == 0 ? titleSize : bodySize;
                float w = OrnateDraw.Measure(t, sz).X;
                if (w > widest) widest = w;
            }

            int panelW = Math.Clamp((int)MathF.Ceiling(widest) + 42, 240, 356);
            int panelH = Math.Min(maxAvailH, topPad + calcTotalTextH() + footerH + bottomPad);

            int invLeft = DisplayRectangle.X;
            int px = invLeft - panelW - 10;
            if (px < 10) px = Math.Max(10, Math.Min(UiScaler.VirtualSize.X - panelW - 10, DisplayRectangle.Right + 10));
            int py = Math.Clamp(DisplayRectangle.Y, 44, Math.Max(44, UiScaler.VirtualSize.Y - 76 - panelH));

            _mobileInspectorRect = new Rectangle(px, py, panelW, panelH);
            _mobileInspectorCloseRect = new Rectangle(px + panelW - 28, py + 6, 22, 22);

            // 1. Gorgeous Ornate Gold-Cornered Frame (user loved this!)
            OrnateDraw.Window(sb, _mobileInspectorRect, 0.97f);
            OrnateWidgets.CloseButton(sb, _mobileInspectorCloseRect, _mobileInspectorPressedBtn == 999, 0.92f);

            // 2. Draw ALL lines CENTERED with crisp MU-classic typography (exact style of Image 2!)
            int curY = py + topPad;
            int contentX = px + 14;
            int contentW = panelW - 28;
            int textLimitBottom = py + panelH - footerH - 4;

            for (int i = 0; i < lines.Count; i++)
            {
                var (text, color) = lines[i];
                if (string.IsNullOrWhiteSpace(text))
                {
                    curY += blankGapH;
                    continue;
                }

                if (curY + 10 > textLimitBottom)
                    break;

                bool isTitle = (i == 0);
                var style = ItemTooltipLines.StyleOf(lines, i);
                bool isBold = isTitle || style.Bold;
                float baseSz = isTitle ? titleSize : bodySize;
                int rowH = isTitle ? titleRowH : bodyRowH;
                int rowW = isTitle ? (contentW - 24) : contentW; // leave clear space for top-right X on title row
                int rowX = isTitle ? (contentX + 12) : contentX;
                float fitSz = OrnateDraw.FitSize(text, baseSz, rowW, minSize: 8.5f);

                OrnateDraw.TextCentered(sb, text, new Rectangle(rowX, curY, rowW, rowH), fitSz, color, 1f, bold: isBold);
                curY += rowH;

                if (isTitle)
                {
                    curY += 4;
                }
            }

            // 3. Bottom Area: Subtle hint (1-2 taps) OR sleek Ornate Action Menu (on 3rd tap!)
            _mobileActionButtons.Clear();
            if (!_mobileShowActions)
            {
                var hintRect = new Rectangle(px + 12, py + panelH - 22, panelW - 24, 16);
                OrnateDraw.TextCentered(sb, "Chạm 3 lần vào vật phẩm để mở thao tác", hintRect, 9.5f, new Color(156, 146, 128), 0.82f, bold: false);
                return;
            }

            int btnStartY = py + panelH - footerH + 4;
            sb.Draw(pixel, new Rectangle(px + 16, btnStartY - 5, panelW - 32, 1), new Color(172, 138, 76) * 0.45f);

            int btnGapX = 6;
            int colW = (panelW - 28 - btnGapX) / 2;
            var btnTex = OrnateAssets.Button;
            var btnPriTex = OrnateAssets.ButtonPrimary;

            for (int i = 0; i < pendingBtns.Count; i++)
            {
                int row = i / 2;
                int col = i % 2;
                bool spanFull = (i == pendingBtns.Count - 1) && (pendingBtns.Count % 2 == 1);
                int bx = px + 14 + (spanFull ? 0 : col * (colW + btnGapX));
                int bw = spanFull ? (panelW - 28) : colW;
                int by = btnStartY + row * (btnH + btnGapY);
                var br = new Rectangle(bx, by, bw, btnH);
                var b = pendingBtns[i];
                _mobileActionButtons.Add((br, b.Id, b.Label, b.Tint, b.Txt, b.Primary));

                bool pressed = _mobileInspectorPressedBtn == i;
                var drawR = pressed ? new Rectangle(br.X + 1, br.Y + 1, br.Width - 2, br.Height - 2) : br;
                var tex = b.Primary && btnPriTex != null ? btnPriTex : btnTex;
                if (tex != null)
                {
                    sb.Draw(tex, drawR, Color.Lerp(Color.White, b.Tint, 0.35f) * (pressed ? 1f : 0.94f));
                }
                else
                {
                    sb.Draw(pixel, drawR, new Color(28, 24, 30) * 0.95f);
                }
                sb.Draw(pixel, new Rectangle(drawR.X, drawR.Y, drawR.Width, 1), b.Tint * 0.72f);
                sb.Draw(pixel, new Rectangle(drawR.X, drawR.Bottom - 1, drawR.Width, 1), b.Tint * 0.48f);
                sb.Draw(pixel, new Rectangle(drawR.X, drawR.Y, 1, drawR.Height), b.Tint * 0.6f);
                sb.Draw(pixel, new Rectangle(drawR.Right - 1, drawR.Y, 1, drawR.Height), b.Tint * 0.6f);

                OrnateDraw.TextCentered(sb, b.Label, drawR, 11f, b.Txt, 1f, bold: b.Primary);
            }
        }
    }
}
'''

with open("Client.Main/Controls/UI/Game/Inventory/InventoryControl.MobileTouch.cs", "w", encoding="utf-8") as f:
    f.write(mobile_inv_v39_cs)
print("[v3.9] Upgraded Mobile Item Inspector: crisp MU-classic centered typography, all lines shown, 3-tap Ornate action menu!")


# ==================================================================
# 17. v4.0: AUTO POPUP (ORNA-VI MU HELPER) + BOTTOM-LEFT ORNATE CHAT + DARK-GOLD NATIVE ANDROID INPUT
# ==================================================================

# 17a. MuHelperWindow.cs: Full Vietnamese Gói A, Mobile-Sized (560x576), Touch Drag Scroll, Zero Focus Loop
mu_helper_window_v40_cs = r'''using System;
using System.Collections.Generic;
using System.Linq;
using Client.Main.Controls.UI.Game.Inventory;
using Client.Main.Controls.UI.Game.PauseMenu.Settings;
using Client.Main.Controls.UI.Ornate;
using Client.Main.Core.Client;
using Client.Main.Core.Utilities;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using Microsoft.Xna.Framework.Input;

namespace Client.Main.Controls.UI.Game.MuHelper
{
    /// <summary>
    /// Cửa sổ Cài Đặt Auto (MU Helper): Săn quái, Kỹ năng đánh, Kỹ năng Buff & Hồi phục, Nhặt đồ (Ex, Ngọc, Thần, Zen, Theo tên).
    /// Lưu cấu hình (0xAE) và Bắt đầu / Dừng (0xBF 0x51). Hỗ trợ cuộn cảm ứng mượt trên Android.
    /// </summary>
    internal sealed class MuHelperWindow : OrnateWindowControl
    {
        private const int WindowWidth = 560, WindowHeight = 576;
        private const int Pad = 22, TabY = 56, TabHeight = 36;
        private const int RowsTop = 102, RowHeight = 32, VisibleRows = 11, ControlWidth = 224;
        private const int InputY = RowsTop + VisibleRows * RowHeight + 8, InputHeight = 32;
        private const int ButtonY = WindowHeight - 58;

        private const int HitSave = FirstHitId, HitStart = FirstHitId + 1, HitAdd = FirstHitId + 2, HitField = FirstHitId + 3;
        private const int HitTab = 100, HitRow = 1000;
        private const int PartRow = 0, PartLeft = 1, PartRight = 2, PartCenter = 3;
        private const int PickupTab = 3;

        private static readonly string[] TabNames = { "Săn quái", "Kỹ năng", "Hỗ trợ", "Nhặt đồ" };
        private static readonly string[] SubConditions = { "2+ quái", "3+ quái", "4+ quái", "5+ quái" };
        private static readonly string[] RavenModes = { "Ngừng", "Tự tấn công", "Đánh cùng chủ" };

        private sealed class ActionRow : SettingOption
        {
            public Action OnClick { get; init; }
        }

        private readonly TextFieldControl _nameField;
        private MuHelperConfig _edit = new();
        private List<SettingOption> _rows = new();
        private int _tab;
        private int _scroll;
        private bool _dirty;

        // Touch / pointer vertical drag scrolling for mobile lists
        private bool _dragListActive;
        private bool _dragListMoved;
        private int _dragStartY;
        private int _dragStartScroll;

        public MuHelperWindow() : base(new Point(WindowWidth, WindowHeight))
        {
            Title = "CÀI ĐẶT AUTO";
            ShowCloseButton = true;
            Visible = false;
            CloseRequested += (_, _) => Hide();

            _nameField = TextFieldControl.Create();
            OrnateWidgets.StyleTextField(_nameField, 13f);
            _nameField.AutoViewSize = false;
            _nameField.Label = "Thêm tên vật phẩm nhặt";
            _nameField.Placeholder = "Nhập tên đồ cần nhặt (VD: Bless)";
            _nameField.X = Pad + 10;
            _nameField.Y = InputY + 4;
            _nameField.ViewSize = _nameField.ControlSize = new Point(WindowWidth - Pad * 2 - 130, InputHeight - 8);
            _nameField.Visible = false;
            _nameField.ValueChanged += (_, _) =>
            {
                string value = new string(_nameField.Value.Where(c => c >= 32 && c < 127).Take(MuHelperConfig.MaxExtraItemNameLength).ToArray());
                if (value != _nameField.Value) _nameField.Value = value;
            };
            _nameField.EnterKeyPressed += (_, _) => MuGame.ScheduleOnMainThread(AddName);
            Controls.Add(_nameField);
        }

        private static CharacterState State => MuGame.Network?.GetCharacterState();

        // ─────────────────────────────── Visibility ───────────────────────────────

        public void Show()
        {
            _edit = MuHelperState.GetConfig(State?.Name).Clone();
            _dirty = false;
            _dragListActive = false;
            _dragListMoved = false;
            Visible = true;
            BringToFront();
            SelectTab(_tab);
        }

        public void Hide()
        {
            BlurName();
            _dragListActive = false;
            _dragListMoved = false;
            Visible = false;
        }

        public void Toggle()
        {
            if (Visible) Hide();
            else Show();
        }

        private void SelectTab(int tab)
        {
            _tab = tab;
            _scroll = 0;
            _rows = BuildRows(tab);
            _nameField.Visible = tab == PickupTab;
            if (tab != PickupTab) BlurName();
        }

        private void FocusName()
        {
            _nameField.Blur();
            _nameField.Focus();
            if (Scene != null) Scene.FocusControl = _nameField;
        }

        private void BlurName()
        {
            _nameField.Blur();
            if (Scene?.FocusControl == _nameField) Scene.FocusControl = null;
        }

        // ─────────────────────────────── Actions ───────────────────────────────

        private void Save()
        {
            _ = MuGame.Network?.GetCharacterService()?.SendMuHelperSaveDataAsync(_edit.ToBytes());
            _dirty = false;
        }

        private void StartOrStop()
        {
            var service = MuGame.Network?.GetCharacterService();
            if (service == null) return;
            if (MuHelperState.IsRunning)
            {
                _ = service.SendMuHelperStatusChangeAsync(true);
                return;
            }

            if (_dirty) Save();
            _ = service.SendMuHelperStatusChangeAsync(false);
        }

        private void AddName()
        {
            string name = _nameField.Value.Trim();
            int free = Array.IndexOf(_edit.ExtraItemNames, string.Empty);
            if (name.Length == 0 || free < 0 || _edit.ExtraItemNames.Contains(name, StringComparer.OrdinalIgnoreCase)) return;
            _edit.ExtraItemNames[free] = name;
            _edit.PickExtraItems = true;
            _nameField.Value = string.Empty;
            Changed();
        }

        private void RemoveName(int index)
        {
            for (int i = index; i < MuHelperConfig.ExtraItemCount - 1; i++)
                _edit.ExtraItemNames[i] = _edit.ExtraItemNames[i + 1];
            _edit.ExtraItemNames[^1] = string.Empty;
            Changed();
        }

        private void Changed()
        {
            _dirty = true;
            int scroll = _scroll;
            _rows = BuildRows(_tab);
            _scroll = Math.Clamp(scroll, 0, MaxScroll);
        }

        // ─────────────────────────────── Rows ───────────────────────────────

        private List<SettingOption> BuildRows(int tab)
        {
            var c = _edit;
            var rows = new List<SettingOption>();
            switch (tab)
            {
                case 0:
                    rows.Add(Header("Săn quái & Phạm vi"));
                    rows.Add(Numbers("Phạm vi săn", 1, 15, 1, " ô", () => c.HuntingRange, v => c.HuntingRange = v));
                    rows.Add(Toggle("Tự quay về vị trí ban đầu", () => c.ReturnToOriginalPosition, v => c.ReturnToOriginalPosition = v));
                    rows.Add(Numbers("Thời gian rời bãi tối đa", 0, 300, 5, " giây", () => c.MaxSecondsAway, v => c.MaxSecondsAway = v));
                    rows.Add(Toggle("Phản công quái tầm xa", () => c.LongRangeCounterAttack, v => c.LongRangeCounterAttack = v));
                    rows.Add(Toggle("Tự vệ khi bị đánh", () => c.UseSelfDefense, v => c.UseSelfDefense = v));
                    rows.Add(Header("Quạ Tinh (Dark Lord)"));
                    rows.Add(Toggle("Sử dụng Quạ Tinh", () => c.UseDarkRaven, v => c.UseDarkRaven = v));
                    rows.Add(Choice("Chế độ Quạ Tinh", RavenModes, () => c.DarkRavenMode, v => c.DarkRavenMode = v));
                    rows.Add(Header("Tiện ích khác"));
                    rows.Add(Toggle("Tự sửa trang bị", () => c.RepairItem, v => c.RepairItem = v));
                    rows.Add(Toggle("Tự nhận tổ đội (Bạn bè)", () => c.AutoAcceptFriend, v => c.AutoAcceptFriend = v));
                    rows.Add(Toggle("Tự nhận tổ đội (Bang hội)", () => c.AutoAcceptGuild, v => c.AutoAcceptGuild = v));
                    break;
                case 1:
                    rows.Add(Header("Kỹ năng đánh chính"));
                    rows.Add(Skill("Kỹ năng đánh", () => c.BasicSkillId, v => c.BasicSkillId = v));
                    rows.Add(Toggle("Đánh thường nếu thiếu Mana", () => c.FallbackBasicAttack, v => c.FallbackBasicAttack = v));
                    rows.Add(Toggle("Combo (Chính + Phụ 1 + Phụ 2)", () => c.UseCombo, v => c.UseCombo = v));
                    rows.Add(Header("Kỹ năng phụ 1"));
                    rows.Add(Skill("Kỹ năng", () => c.ActivationSkill1Id, v => c.ActivationSkill1Id = v));
                    rows.Add(Toggle("Dùng theo chu kỳ", () => c.Skill1UseTimer, v => c.Skill1UseTimer = v));
                    rows.Add(Numbers("Chu kỳ", 0, 60, 1, " giây", () => c.DelaySkill1, v => c.DelaySkill1 = v));
                    rows.Add(Toggle("Dùng theo điều kiện", () => c.Skill1UseCondition, v => c.Skill1UseCondition = v));
                    rows.Add(Choice("Điều kiện", new[] { "Quái xung quanh", "Quái đang đánh" }, () => c.Skill1ConditionAttacking ? 1 : 0, v => c.Skill1ConditionAttacking = v == 1));
                    rows.Add(Choice("Số lượng", SubConditions, () => c.Skill1SubCondition, v => c.Skill1SubCondition = v));
                    rows.Add(Header("Kỹ năng phụ 2"));
                    rows.Add(Skill("Kỹ năng", () => c.ActivationSkill2Id, v => c.ActivationSkill2Id = v));
                    rows.Add(Toggle("Dùng theo chu kỳ", () => c.Skill2UseTimer, v => c.Skill2UseTimer = v));
                    rows.Add(Numbers("Chu kỳ", 0, 60, 1, " giây", () => c.DelaySkill2, v => c.DelaySkill2 = v));
                    rows.Add(Toggle("Dùng theo điều kiện", () => c.Skill2UseCondition, v => c.Skill2UseCondition = v));
                    rows.Add(Choice("Điều kiện", new[] { "Quái xung quanh", "Quái đang đánh" }, () => c.Skill2ConditionAttacking ? 1 : 0, v => c.Skill2ConditionAttacking = v == 1));
                    rows.Add(Choice("Số lượng", SubConditions, () => c.Skill2SubCondition, v => c.Skill2SubCondition = v));
                    break;
                case 2:
                    rows.Add(Header("Hồi phục HP"));
                    rows.Add(Toggle("Tự bơm bình máu", () => c.UseHealPotion, v => c.UseHealPotion = v));
                    rows.Add(Numbers("Bơm máu khi HP dưới", 10, 90, 10, "%", () => c.PotionThreshold, v => c.PotionThreshold = v));
                    rows.Add(Toggle("Tự hồi máu (Kỹ năng)", () => c.AutoHeal, v => c.AutoHeal = v));
                    rows.Add(Numbers("Hồi máu khi HP dưới", 10, 90, 10, "%", () => c.HealThreshold, v => c.HealThreshold = v));
                    rows.Add(Toggle("Hút máu (Drain Life)", () => c.UseDrainLife, v => c.UseDrainLife = v));
                    rows.Add(Numbers("Hút máu khi HP dưới", 10, 90, 10, "%", () => c.DrainLifeThreshold, v => c.DrainLifeThreshold = v));
                    rows.Add(Header("Kỹ năng Buff"));
                    for (int i = 0; i < c.BuffSkillIds.Length; i++)
                    {
                        int slot = i;
                        rows.Add(Skill($"Kỹ năng Buff {i + 1}", () => c.BuffSkillIds[slot], v => c.BuffSkillIds[slot] = v));
                    }
                    rows.Add(Toggle("Tự Buff lại khi hết", () => c.BuffOnDuration, v => c.BuffOnDuration = v));
                    rows.Add(Numbers("Buff lại sau mỗi", 0, 600, 10, " giây", () => c.BuffIntervalSeconds, v => c.BuffIntervalSeconds = v));
                    rows.Add(Header("Hỗ trợ Tổ đội"));
                    rows.Add(Toggle("Hỗ trợ Tổ đội", () => c.SupportParty, v => c.SupportParty = v));
                    rows.Add(Toggle("Buff Tổ đội khi hết", () => c.BuffDurationForParty, v => c.BuffDurationForParty = v));
                    rows.Add(Toggle("Hồi máu Tổ đội", () => c.AutoHealParty, v => c.AutoHealParty = v));
                    rows.Add(Numbers("Hồi máu đồng đội dưới", 10, 90, 10, "%", () => c.HealPartyThreshold, v => c.HealPartyThreshold = v));
                    break;
                default:
                    rows.Add(Header("Nhặt đồ tự động"));
                    rows.Add(Numbers("Phạm vi nhặt", 1, 15, 1, " ô", () => c.ObtainRange, v => c.ObtainRange = v));
                    rows.Add(Toggle("Nhặt tất cả vật phẩm", () => c.PickAllItems, v => c.PickAllItems = v));
                    rows.Add(Toggle("Nhặt theo mục chọn", () => c.PickSelectItems, v => c.PickSelectItems = v));
                    rows.Add(Toggle("  Ngọc (Bless, Soul, Chaos...)", () => c.PickJewel, v => c.PickJewel = v));
                    rows.Add(Toggle("  Đồ Hoàn Hảo (Ex)", () => c.PickExcellent, v => c.PickExcellent = v));
                    rows.Add(Toggle("  Đồ Thần (Ancient)", () => c.PickAncient, v => c.PickAncient = v));
                    rows.Add(Toggle("  Zen (Tiền)", () => c.PickZen, v => c.PickZen = v));
                    rows.Add(Toggle("  Theo tên vật phẩm", () => c.PickExtraItems, v => c.PickExtraItems = v));
                    rows.Add(Header("Danh sách tên (chạm để xóa)"));
                    for (int i = 0; i < c.ExtraItemNames.Length; i++)
                    {
                        int index = i;
                        if (c.ExtraItemNames[i].Length > 0)
                            rows.Add(new ActionRow { Label = c.ExtraItemNames[i], OnClick = () => RemoveName(index) });
                    }
                    break;
            }

            return rows;
        }

        private static SettingHeader Header(string label) => new() { Label = label };

        private static SettingToggle Toggle(string label, Func<bool> get, Action<bool> set)
            => new() { Label = label, Get = get, Set = set };

        private static SettingChoice Choice(string label, IReadOnlyList<string> names, Func<int> get, Action<int> set)
            => new() { Label = label, Choices = names, GetIndex = get, SetIndex = set };

        private static SettingChoice Values(string label, IReadOnlyList<string> names, List<int> values, Func<int> get, Action<int> set)
            => new() { Label = label, Choices = names, GetIndex = () => values.IndexOf(get()), SetIndex = i => set(values[i]) };

        private static SettingChoice Numbers(string label, int min, int max, int step, string suffix, Func<int> get, Action<int> set)
        {
            var values = new List<int>();
            for (int v = min; v <= max; v += step) values.Add(v);
            int current = get();
            if (!values.Contains(current)) { values.Add(current); values.Sort(); }
            return Values(label, values.Select(v => v + suffix).ToList(), values, get, set);
        }

        private static SettingChoice Skill(string label, Func<int> get, Action<int> set)
        {
            var values = new List<int> { 0 };
            if (State != null)
                values.AddRange(State.GetSkills().Select(s => (int)s.SkillId).Distinct().OrderBy(id => id));
            if (!values.Contains(get())) values.Add(get());
            var names = values.Select(id => id == 0 ? "Không chọn" : SkillDatabase.GetSkillName(id)).ToList();
            return Values(label, names, values, get, set);
        }

        // ─────────────────────────────── Layout ───────────────────────────────

        private int MaxScroll => Math.Max(0, _rows.Count - VisibleRows);
        private Rectangle RowsArea => At(Pad, RowsTop, WindowWidth - Pad * 2, VisibleRows * RowHeight);
        private Rectangle TabBounds(int i)
        {
            int width = (WindowWidth - Pad * 2 - 3 * 6) / TabNames.Length;
            return At(Pad + i * (width + 6), TabY, width, TabHeight);
        }
        private Rectangle RowBounds(int visibleIndex) => At(Pad, RowsTop + visibleIndex * RowHeight, WindowWidth - Pad * 2 - (MaxScroll > 0 ? 12 : 0), RowHeight - 2);
        private static Rectangle ControlBounds(Rectangle row) => new(row.Right - ControlWidth - 6, row.Y, ControlWidth, row.Height);
        private Rectangle FieldBounds => At(Pad, InputY, WindowWidth - Pad * 2 - 114, InputHeight);
        private Rectangle AddBounds => At(WindowWidth - Pad - 104, InputY - 1, 104, InputHeight + 2);
        private Rectangle SaveBounds => At(WindowWidth - Pad - 246, ButtonY, 114, 42);
        private Rectangle StartBounds => At(WindowWidth - Pad - 124, ButtonY, 124, 42);

        // ─────────────────────────────── Input ───────────────────────────────

        public override void Update(GameTime gameTime)
        {
            if (Visible && MaxScroll > 0)
            {
                var ptr = OrnatePointer.Capture();
                if (ptr.Pressed && RowsArea.Contains(ptr.Position))
                {
                    _dragListActive = true;
                    _dragListMoved = false;
                    _dragStartY = ptr.Position.Y;
                    _dragStartScroll = _scroll;
                }
                else if (_dragListActive && ptr.Down)
                {
                    int dy = ptr.Position.Y - _dragStartY;
                    if (Math.Abs(dy) >= 12)
                    {
                        _dragListMoved = true;
                        int deltaRows = dy / RowHeight;
                        _scroll = Math.Clamp(_dragStartScroll - deltaRows, 0, MaxScroll);
                        Clicks.CancelPress();
                    }
                }
                else if (_dragListActive && !ptr.Down)
                {
                    if (_dragListMoved)
                        Clicks.CancelPress();
                    _dragListActive = false;
                    _dragListMoved = false;
                }
            }

            base.Update(gameTime);
            if (!Visible) return;

            if (MuGame.Instance.Keyboard.IsKeyDown(Keys.Escape) && MuGame.Instance.PrevKeyboard.IsKeyUp(Keys.Escape))
            {
                Scene?.ConsumeKeyboardEscape();
                Hide();
                return;
            }

            var mouse = MuGame.Instance.UiMouseState;
            if (DisplayRectangle.Contains(mouse.Position) && mouse.LeftButton == ButtonState.Pressed)
                Scene?.SetMouseInputConsumed();
        }

        public override bool ProcessMouseScroll(int scrollDelta)
        {
            if (!Visible) return false;
            _scroll = Math.Clamp(_scroll + (scrollDelta > 0 ? -1 : 1), 0, MaxScroll);
            return true;
        }

        protected override int HitTest(Point p)
        {
            if (SaveBounds.Contains(p)) return HitSave;
            if (StartBounds.Contains(p)) return HitStart;
            if (_tab == PickupTab && AddBounds.Contains(p)) return HitAdd;
            if (_tab == PickupTab && FieldBounds.Contains(p)) return HitField;

            for (int i = 0; i < TabNames.Length; i++)
                if (TabBounds(i).Contains(p))
                    return HitTab + i;

            for (int v = 0; v < VisibleRows && _scroll + v < _rows.Count; v++)
            {
                int index = _scroll + v;
                Rectangle row = RowBounds(v);
                if (!row.Contains(p) || _rows[index] is SettingHeader)
                    continue;

                int part = PartRow;
                if (_rows[index] is SettingChoice)
                {
                    Rectangle box = OrnateWidgets.ChoiceBox(ControlBounds(row));
                    part = OrnateWidgets.ChoiceLeft(box).Contains(p) ? PartLeft
                        : OrnateWidgets.ChoiceRight(box).Contains(p) ? PartRight
                        : PartCenter;
                }

                return HitRow + index * 4 + part;
            }

            return HitNone;
        }

        protected override void OnActivate(int hit)
        {
            if (_dragListMoved) return;

            if (hit == HitField)
            {
                FocusName();
                return;
            }

            BlurName();
            if (hit == HitSave) { PlayClickSound(); Save(); return; }
            if (hit == HitStart) { PlayClickSound(); StartOrStop(); return; }
            if (hit == HitAdd) { PlayClickSound(); AddName(); return; }
            if (hit >= HitTab && hit < HitRow)
            {
                if (hit - HitTab != _tab) { PlayClickSound(); SelectTab(hit - HitTab); }
                return;
            }

            if (hit < HitRow || (hit - HitRow) / 4 >= _rows.Count) return;
            int part = (hit - HitRow) % 4;
            switch (_rows[(hit - HitRow) / 4])
            {
                case SettingToggle toggle:
                    toggle.Set(!toggle.Get());
                    break;
                case SettingChoice choice when choice.Choices.Count > 0:
                    int current = choice.GetIndex(), count = choice.Choices.Count;
                    int next = part switch
                    {
                        PartLeft => Math.Max(0, current - 1),
                        PartRight => Math.Min(count - 1, current + 1),
                        _ => (current + 1) % count
                    };
                    if (next == current) return;
                    choice.SetIndex(next);
                    break;
                case ActionRow action:
                    action.OnClick();
                    PlayClickSound();
                    return;
                default:
                    return;
            }

            PlayClickSound();
            Changed();
        }

        // ─────────────────────────────── Draw ───────────────────────────────

        public override void Draw(GameTime gameTime)
        {
            using (PlayerShopUi.BeginUiBatch())
                base.Draw(gameTime);
        }

        protected override void DrawContent(SpriteBatch sb, float a)
        {
            for (int i = 0; i < TabNames.Length; i++)
            {
                bool active = i == _tab;
                var state = new WidgetState(Hover: Clicks.IsHover(HitTab + i) || active, Pressed: Clicks.IsPressed(HitTab + i));
                if (active)
                    OrnateWidgets.PrimaryButton(sb, TabBounds(i), TabNames[i], state, a);
                else
                    OrnateWidgets.Button(sb, TabBounds(i), TabNames[i], state, a, overhang: 0.3f);
            }

            for (int v = 0; v < VisibleRows && _scroll + v < _rows.Count; v++)
                DrawRow(sb, _scroll + v, RowBounds(v), a);
            OrnateWidgets.Scrollbar(sb, At(WindowWidth - Pad - 6, RowsTop, 5, VisibleRows * RowHeight - 2), _scroll, VisibleRows, _rows.Count, a);

            if (_tab == PickupTab)
            {
                OrnateWidgets.InputFrame(sb, FieldBounds, _nameField.IsFocused, false, a);
                if (string.IsNullOrEmpty(_nameField.Value) && !_nameField.IsFocused)
                    OrnateDraw.TextLeft(sb, "Chạm để thêm tên vật phẩm...", new Rectangle(FieldBounds.X + 12, FieldBounds.Y, FieldBounds.Width - 20, FieldBounds.Height), 12f, OrnateStyle.TextDisabled, a);
                OrnateWidgets.Button(sb, AddBounds, "Thêm", new WidgetState(Clicks.IsHover(HitAdd), Clicks.IsPressed(HitAdd)), a, overhang: 0.3f);
            }
            else if (MaxScroll > 0)
            {
                OrnateDraw.TextCentered(sb, "Vuốt lên / xuống để xem thêm tùy chọn", At(Pad, InputY, WindowWidth - Pad * 2, 22), 11f, OrnateStyle.TextMuted, a * 0.85f);
            }

            string status = MuHelperState.IsRunning
                ? $"Đang chạy - {MuHelperState.TotalZenCost:N0} Zen"
                : _dirty ? "Chưa lưu thay đổi" : "Đang tắt";
            OrnateDraw.TextLeft(sb, status, At(Pad, ButtonY, WindowWidth - Pad * 2 - 256, 42), 13f,
                MuHelperState.IsRunning ? new Color(122, 245, 152) : OrnateStyle.TextMuted, a);
            OrnateWidgets.Button(sb, SaveBounds, "Lưu", new WidgetState(Clicks.IsHover(HitSave), Clicks.IsPressed(HitSave)), a, overhang: 0.3f);
            OrnateWidgets.PrimaryButton(sb, StartBounds, MuHelperState.IsRunning ? "DỪNG" : "BẮT ĐẦU",
                new WidgetState(Clicks.IsHover(HitStart), Clicks.IsPressed(HitStart)), a);
        }

        private void DrawRow(SpriteBatch sb, int index, Rectangle row, float a)
        {
            SettingOption option = _rows[index];
            if (option is SettingHeader)
            {
                OrnateWidgets.SectionHeader(sb, row, option.Label, a);
                return;
            }

            int hover = Clicks.Hover;
            bool hovered = hover >= HitRow && (hover - HitRow) / 4 == index;
            OrnateWidgets.RowBackground(sb, row, index, hovered, a);
            OrnateDraw.TextLeft(sb, option.Label, new Rectangle(row.X + 12, row.Y, row.Width - ControlWidth - 20, row.Height), 12.5f,
                hovered ? Color.White : OrnateStyle.TextLight, a);

            Rectangle control = ControlBounds(row);
            switch (option)
            {
                case SettingToggle toggle:
                    OrnateWidgets.Toggle(sb, control, toggle.Get(), a);
                    break;
                case SettingChoice choice:
                    int current = choice.GetIndex();
                    string text = current >= 0 && current < choice.Choices.Count ? choice.Choices[current] : "-";
                    OrnateWidgets.Choice(sb, control, Fit(text),
                        canLeft: current > 0, canRight: current < choice.Choices.Count - 1,
                        hoverLeft: hover == HitRow + index * 4 + PartLeft, hoverRight: hover == HitRow + index * 4 + PartRight, a);
                    break;
                case ActionRow:
                    OrnateDraw.TextCentered(sb, "Xóa", control, 12f, hovered ? new Color(255, 132, 124) : OrnateStyle.Gold, a);
                    break;
            }
        }

        private static string Fit(string text)
        {
            const float size = 13f, maxWidth = ControlWidth - 64;
            if (OrnateDraw.Measure(text, size).X <= maxWidth) return text;
            for (int length = text.Length - 1; length > 0; length--)
            {
                string candidate = text[..length].TrimEnd() + "..";
                if (OrnateDraw.Measure(candidate, size).X <= maxWidth) return candidate;
            }
            return text;
        }
    }
}
'''

with open("Client.Main/Controls/UI/Game/MuHelper/MuHelperWindow.cs", "w", encoding="utf-8") as f:
    f.write(mu_helper_window_v40_cs)
print("[v4.0] Upgraded MuHelperWindow: Full Vietnamese, mobile-sized Ornate popup, touch drag scroll!")

# 17b. GameSceneMuHelperController.cs: Vietnamese messages + clean HUD bar under Top Bar
with open("Client.Main/Scenes/GameScene/GameSceneMuHelperController.cs", "r", encoding="utf-8") as f:
    src = f.read()

mh_replacements = [
    ("Margin = new Margin { Top = 70 },", "Margin = new Margin { Top = 44 },"),
    ('Finish("MU Helper stopped.");', 'Finish("Đã tắt Auto.");'),
    ('Stop("MU Helper stopped: character died.");', 'Stop("Đã tắt Auto: nhân vật đã tử trận.");'),
    ('Stop("MU Helper stopped: map changed.");', 'Stop("Đã tắt Auto: đã đổi bản đồ.");'),
    ('Stop("MU Helper stopped: entered a safe zone.");', 'Stop("Đã tắt Auto: đã vào khu vực an toàn.");'),
    ('Chat("MU Helper started.");', 'Chat("Đã bật Auto.");'),
    ('_scene.ChatLog?.AddMessage("System", message, MessageType.System);', '_scene.ChatLog?.AddMessage("Hệ thống", message, MessageType.System);'),
    ('$"MU HELPER  {(int)elapsed.TotalHours:00}:{elapsed.Minutes:00}:{elapsed.Seconds:00}  -  {MuHelperState.TotalZenCost:N0} zen";',
     '$"AUTO ĐANG CHẠY  {(int)elapsed.TotalHours:00}:{elapsed.Minutes:00}:{elapsed.Seconds:00}  -  {MuHelperState.TotalZenCost:N0} Zen";'),
]
for old_s, new_s in mh_replacements:
    if old_s in src:
        src = src.replace(old_s, new_s, 1)

with open("Client.Main/Scenes/GameScene/GameSceneMuHelperController.cs", "w", encoding="utf-8") as f:
    f.write(src)
print("[v4.0] Localized GameSceneMuHelperController messages & positioned HUD cleanly!")

# 17c. TouchMenuControl.cs: Wire Auto button -> MuHelperWindow popup & reflect MuHelperState.IsRunning
with open("Client.Main/Controls/UI/Game/Hud/Classic/TouchMenuControl.cs", "r", encoding="utf-8") as f:
    src = f.read()

old_auto_case = """                case 1:
                    gs.ClassicTouchActions?.ToggleAutoBattle();
                    break;"""
new_auto_case = """                case 1:
                    if (gs.MuHelper?.Window != null)
                    {
                        gs.MuHelper.Window.Toggle();
                        if (gs.MuHelper.Window.Visible)
                            gs.MuHelper.Window.BringToFront();
                        SoundController.Instance.PlayBuffer("Sound/iButtonClick.wav");
                    }
                    else
                    {
                        gs.ClassicTouchActions?.ToggleAutoBattle();
                    }
                    break;"""
assert old_auto_case in src, "TouchMenuControl case 1 not found"
src = src.replace(old_auto_case, new_auto_case, 1)

old_auto_flag = "bool autoOn = gs?.ClassicTouchActions?.IsAutoBattleActive == true;"
new_auto_flag = "bool autoOn = MuHelperState.IsRunning || gs?.ClassicTouchActions?.IsAutoBattleActive == true;"
assert old_auto_flag in src, "TouchMenuControl autoOn flag not found"
src = src.replace(old_auto_flag, new_auto_flag, 1)

with open("Client.Main/Controls/UI/Game/Hud/Classic/TouchMenuControl.cs", "w", encoding="utf-8") as f:
    f.write(src)
print("[v4.0] Wired Top Bar Auto button to MuHelperWindow popup!")

# 17d. VirtualJoystickControl.cs: Yield & hide cleanly when bottom-left Chat or Auto popup is open
with open("Client.Main/Controls/UI/Game/Hud/Classic/VirtualJoystickControl.cs", "r", encoding="utf-8") as f:
    src = f.read()

old_joy_head = """            var hero = (Scene as GameScene)?.Hero;
            var touches = MuGame.Instance.Touch;"""
new_joy_head = """            var gs = Scene as GameScene;
            if (gs?.ChatInput?.Visible == true || gs?.MuHelper?.Window?.Visible == true)
            {
                _touchId = -1;
                _active = false;
                IsDragging = false;
                _knob = Vector2.Zero;
                return;
            }
            var hero = gs?.Hero;
            var touches = MuGame.Instance.Touch;"""
assert old_joy_head in src, "VirtualJoystickControl hero header not found"
src = src.replace(old_joy_head, new_joy_head, 1)

old_joy_draw = """        public override void Draw(GameTime gameTime)
        {
            if (!Visible) return;"""
new_joy_draw = """        public override void Draw(GameTime gameTime)
        {
            if (!Visible) return;
            if ((Scene as GameScene)?.ChatInput?.Visible == true) return;"""
assert old_joy_draw in src, "VirtualJoystickControl Draw header not found"
src = src.replace(old_joy_draw, new_joy_draw, 1)

with open("Client.Main/Controls/UI/Game/Hud/Classic/VirtualJoystickControl.cs", "w", encoding="utf-8") as f:
    f.write(src)
print("[v4.0] VirtualJoystick yields cleanly to bottom-left Chat & Auto popup!")

# 17e. GameScene.cs: Bottom-Left Classic Chat Input & ChatLog positioning
with open("Client.Main/Scenes/GameScene.cs", "r", encoding="utf-8") as f:
    src = f.read()

old_gs_chat = """                _chatLog.X = 196;
                _chatLog.Y = UiScaler.VirtualSize.Y - 78 - Math.Max(1, _chatLog.ViewSize.Y);
                int cw = Math.Max(420, _chatInput.ViewSize.X);
                _chatInput.X = Math.Max(8, (UiScaler.VirtualSize.X - cw) / 2);
                _chatInput.Y = 52;"""
new_gs_chat = """                int chatH = Math.Max(116, _chatInput.ViewSize.Y);
                _chatInput.X = 10;
                _chatInput.Y = Math.Max(46, UiScaler.VirtualSize.Y - 72 - chatH - 4);
                _chatLog.X = 12;
                int logH = Math.Max(1, _chatLog.ViewSize.Y);
                _chatLog.Y = Math.Max(44, (_chatInput.Visible ? _chatInput.Y - 6 : UiScaler.VirtualSize.Y - 78) - logH);"""
assert old_gs_chat in src, "GameScene ApplyChatThemeLayout classic block not found for v4.0"
src = src.replace(old_gs_chat, new_gs_chat, 1)

with open("Client.Main/Scenes/GameScene.cs", "w", encoding="utf-8") as f:
    f.write(src)
print("[v4.0] Positioned classic ChatInput & ChatLog cleanly at bottom-left!")

# 17f. ChatInputBoxControl.cs: Bottom-Left Big Touch Chat with Full Hybrid Ornate Modern Styling
with open("Client.Main/Controls/UI/Game/Chat/ChatInputBoxControl.cs", "r", encoding="utf-8") as f:
    src = f.read()

if "using Client.Main.Controls.UI.Ornate;" not in src:
    src = src.replace(
        "using Client.Main.Controls.UI.Common;",
        "using Client.Main.Controls.UI.Common;\nusing Client.Main.Controls.UI.Ornate;",
        1
    )

old_chat_btn_layout = """            // Mobile Classic Chat: Big touch-friendly input (516x44) + GUI send + X close + large channel buttons
            _chatInput.X = 10;
            _chatInput.Y = 54;
            _chatInput.ViewSize = new Point(size.X - 136, 52);
            _chatInput.ControlSize = _chatInput.ViewSize;
            _chatInput.FontSize = 15f;
            _chatInput.BackgroundColor = Color.Transparent;
            _chatInput.TextColor = ModernHudTheme.TextWhite;

            _whisperIdInput.X = 10;
            _whisperIdInput.Y = 50;
            _whisperIdInput.ViewSize = new Point(120, 44);
            _whisperIdInput.ControlSize = _whisperIdInput.ViewSize;
            _whisperIdInput.FontSize = 14f;
            _whisperIdInput.BackgroundColor = Color.Transparent;
            _whisperIdInput.TextColor = ModernHudTheme.TextGray;

            int buttonWidth = 86;
            int buttonHeight = 38;
            int buttonGap = 6;
            for (int i = 0; i < _typeButtons.Length; i++)
            {
                _typeButtons[i].X = 10 + i * (buttonWidth + buttonGap);
                _typeButtons[i].Y = 8;
                _typeButtons[i].ViewSize = new Point(buttonWidth, buttonHeight);
                _typeButtons[i].TileWidth = buttonWidth;
                _typeButtons[i].TileHeight = buttonHeight;
                _typeButtons[i].Interactive = false;
            }

            // Keep only LOG toggle in top row; hide redundant tiny PC-only chrome buttons on mobile
            _chatLogToggleButton.X = 10 + 4 * (buttonWidth + buttonGap);
            _chatLogToggleButton.Y = 8;
            _chatLogToggleButton.ViewSize = new Point(buttonWidth, buttonHeight);
            _chatLogToggleButton.TileWidth = buttonWidth;
            _chatLogToggleButton.TileHeight = buttonHeight;
            _chatLogToggleButton.Interactive = false;"""

new_chat_btn_layout = """            // Mobile Bottom-Left Ornate Chat (680x116): Big touch-friendly input + Ornate channel buttons + Ornate GỬI & X close
            _chatInput.X = 12;
            _chatInput.Y = 56;
            _chatInput.ViewSize = new Point(size.X - 138, 48);
            _chatInput.ControlSize = _chatInput.ViewSize;
            _chatInput.FontSize = 15f;
            _chatInput.BackgroundColor = Color.Transparent;
            _chatInput.TextColor = ModernHudTheme.TextWhite;

            _whisperIdInput.X = 12;
            _whisperIdInput.Y = 56;
            _whisperIdInput.ViewSize = new Point(120, 48);
            _whisperIdInput.ControlSize = _whisperIdInput.ViewSize;
            _whisperIdInput.FontSize = 14f;
            _whisperIdInput.BackgroundColor = Color.Transparent;
            _whisperIdInput.TextColor = ModernHudTheme.TextGray;

            int buttonWidth = Math.Clamp((size.X - 88) / 5 - 6, 76, 108);
            int buttonHeight = 38;
            int buttonGap = 6;
            for (int i = 0; i < _typeButtons.Length; i++)
            {
                _typeButtons[i].X = 12 + i * (buttonWidth + buttonGap);
                _typeButtons[i].Y = 10;
                _typeButtons[i].ViewSize = new Point(buttonWidth, buttonHeight);
                _typeButtons[i].TileWidth = buttonWidth;
                _typeButtons[i].TileHeight = buttonHeight;
                _typeButtons[i].Interactive = false;
            }

            _chatLogToggleButton.X = 12 + 4 * (buttonWidth + buttonGap);
            _chatLogToggleButton.Y = 10;
            _chatLogToggleButton.ViewSize = new Point(buttonWidth, buttonHeight);
            _chatLogToggleButton.TileWidth = buttonWidth;
            _chatLogToggleButton.TileHeight = buttonHeight;
            _chatLogToggleButton.Interactive = false;"""
assert old_chat_btn_layout in src, "ChatInputBoxControl button layout block not found"
src = src.replace(old_chat_btn_layout, new_chat_btn_layout, 1)

old_chat_show_v39 = """            if (IsSeason6)
            {
                ApplyThemeLayout();
                X = Math.Max(8, (UiScaler.VirtualSize.X - ViewSize.X) / 2);
                Y = 46;
                _isWhisperSendMode = false;
                _whisperIdInput.Visible = false;
            }
            _chatInput.Value = string.Empty; // Clear text on show.
            _chatInput.Focus();
            if (Scene != null) Scene.FocusControl = _chatInput;
            _chatInput.MoveCursorToEnd();"""

new_chat_show_v40 = """            if (IsSeason6)
            {
                ApplyThemeLayout();
                SyncMobileBottomLeftPosition(true);
                _isWhisperSendMode = false;
                _whisperIdInput.Visible = false;
                _suppressNextEnter = false;
                UpdateMobileChatChannelLabel();
            }
            _chatInput.Value = string.Empty; // Clear text on show.
            if (!OperatingSystem.IsAndroid())
            {
                _chatInput.Focus();
                if (Scene != null) Scene.FocusControl = _chatInput;
                _chatInput.MoveCursorToEnd();
            }"""
assert old_chat_show_v39 in src, "ChatInputBoxControl Show v39 block not found"
src = src.replace(old_chat_show_v39, new_chat_show_v40, 1)

old_chat_hide = """            // Play sound on closing.
            SoundController.Instance.PlayBuffer("Sound/iButtonClick.wav");
        }"""
new_chat_hide = """            if (IsSeason6)
                SyncMobileBottomLeftPosition(false);

            // Play sound on closing.
            SoundController.Instance.PlayBuffer("Sound/iButtonClick.wav");
        }"""
assert old_chat_hide in src, "ChatInputBoxControl Hide block not found"
src = src.replace(old_chat_hide, new_chat_hide, 1)

# Replace HandleMobileChatTouch & DrawSeason6 with Ornate Bottom-Left implementation
old_mobile_rect_anchor = "        private Rectangle MobileChatCloseRect => new(DisplayRectangle.Right - 58, DisplayRectangle.Y + 8, 48, 38);"
end_draw_s6_anchor = """            {
                float ssc = 0.72f;
                var ssz = font.MeasureString("GỬI") * ssc;
                spriteBatch.DrawString(font, "GỬI", new Vector2(sendR.Center.X - ssz.X / 2f, sendR.Center.Y - ssz.Y / 2f), Color.White, 0f, Vector2.Zero, ssc, SpriteEffects.None, 0f);
            }
        }"""
i_start = src.find(old_mobile_rect_anchor)
i_end = src.find(end_draw_s6_anchor)
assert i_start >= 0 and i_end > i_start, "ChatInputBoxControl v39 DrawSeason6 bounds not found"

new_mobile_chat_v40 = """        private Rectangle MobileChatCloseRect => new(DisplayRectangle.Right - 50, DisplayRectangle.Y + 10, 38, 38);
        private Rectangle MobileChatSendRect  => new(DisplayRectangle.Right - 118, DisplayRectangle.Y + 56, 106, 48);
        private Rectangle MobileChatInputRect => new(DisplayRectangle.X + 12, DisplayRectangle.Y + 56, DisplayRectangle.Width - 138, 48);

        private void UpdateMobileChatChannelLabel()
        {
            if (_chatInput == null) return;
            _chatInput.Label = _currentInputType switch
            {
                InputMessageType.Party => "Chat - Tổ đội",
                InputMessageType.Guild => "Chat - Bang hội",
                InputMessageType.Gens => "Chat - Gens",
                _ => "Chat - Tất cả"
            };
        }

        private void SyncMobileBottomLeftPosition(bool chatOpen)
        {
            int vw = Math.Max(640, UiScaler.VirtualSize.X);
            int vh = Math.Max(360, UiScaler.VirtualSize.Y);
            int targetW = Math.Min(680, Math.Max(520, vw - 24));
            if (ViewSize.X != targetW || ViewSize.Y != 116)
            {
                ViewSize = new Point(targetW, 116);
                ControlSize = ViewSize;
                ApplyThemeLayout();
            }

            X = 10;
            Y = Math.Max(46, vh - 72 - ViewSize.Y - 4);

            if (_chatLogWindowRef != null)
            {
                _chatLogWindowRef.X = 12;
                int logH = Math.Max(1, _chatLogWindowRef.ViewSize.Y);
                _chatLogWindowRef.Y = Math.Max(44, (chatOpen ? Y - 6 : vh - 78) - logH);
            }
        }

        private void HandleMobileChatTouch()
        {
            SyncMobileBottomLeftPosition(true);

            var panel = DisplayRectangle;
            Point pt = Point.Zero;
            bool isDown = false;
            bool justPressed = false;

            var touches = MuGame.Instance.Touch;
            if (touches.Count > 0)
            {
                for (int i = 0; i < touches.Count; i++)
                {
                    var t = touches[i];
                    if (t.State == TouchLocationState.Pressed || t.State == TouchLocationState.Moved)
                    {
                        var vp = UiScaler.ToVirtual(t.Position);
                        var p = new Point((int)vp.X, (int)vp.Y);
                        if (panel.Contains(p))
                        {
                            pt = p;
                            isDown = true;
                            if (t.State == TouchLocationState.Pressed && !_mobileChatTouchWasDown)
                                justPressed = true;
                            break;
                        }
                    }
                }
                _mobileChatTouchWasDown = isDown;
            }
            else
            {
                _mobileChatTouchWasDown = false;
                var mouse = MuGame.Instance.UiMouseState;
                var prev = MuGame.Instance.PrevUiMouseState;
                if (panel.Contains(mouse.Position))
                {
                    isDown = mouse.LeftButton == ButtonState.Pressed;
                    justPressed = isDown && prev.LeftButton == ButtonState.Released;
                    pt = mouse.Position;
                }
            }

            _mobileChatPressed = -1;
            if (!isDown)
                return;

            Scene?.SetMouseInputConsumed();

            int hit = -1;
            if (MobileChatCloseRect.Contains(pt)) hit = 100;
            else if (MobileChatSendRect.Contains(pt)) hit = 101;
            else if (MobileChatInputRect.Contains(pt)) hit = 102;
            else if (_chatLogToggleButton != null && _chatLogToggleButton.DisplayRectangle.Contains(pt)) hit = 10;
            else
            {
                for (int i = 0; i < _typeButtons.Length; i++)
                {
                    if (_typeButtons[i] != null && _typeButtons[i].DisplayRectangle.Contains(pt)) { hit = i; break; }
                }
            }

            _mobileChatPressed = hit;
            if (!justPressed || hit < 0)
                return;

            if (hit == 100)
            {
                Hide();
            }
            else if (hit == 101)
            {
                _suppressNextEnter = false;
                ProcessEnterKey();
            }
            else if (hit == 102)
            {
                UpdateMobileChatChannelLabel();
                _suppressNextEnter = false;
                _chatInput.Blur();
                _chatInput.Focus();
                if (Scene != null) Scene.FocusControl = _chatInput;
            }
            else if (hit == 10)
            {
                ToggleChatLogVisibility();
                SoundController.Instance.PlayBuffer("Sound/iButtonClick.wav");
            }
            else if (hit >= 0 && hit < _typeButtons.Length)
            {
                SetInputType((InputMessageType)hit);
                UpdateMobileChatChannelLabel();
                SoundController.Instance.PlayBuffer("Sound/iButtonClick.wav");
            }
        }

        private void DrawSeason6()
        {
            SpriteBatch spriteBatch = GraphicsManager.Instance.Sprite;
            Texture2D pixel = GraphicsManager.Instance.Pixel;
            if (spriteBatch == null || pixel == null)
                return;

            Rectangle panel = DisplayRectangle;
            float a = Alpha;

            // Hybrid Modern Ornate window frame matching Top Bar / Bottom Bar / Inventory / Auto
            OrnateDraw.Window(spriteBatch, panel, a * 0.97f);

            // Top Row: 4 Channel Tabs + LỊCH SỬ using matching Ornate Button kit
            SpriteControl[] topBtns = { _typeButtons[0], _typeButtons[1], _typeButtons[2], _typeButtons[3], _chatLogToggleButton };
            string[] topLabels = { "TẤT CẢ", "TỔ ĐỘI", "BANG", "GENS", "LỊCH SỬ" };
            int[] hitIds = { 0, 1, 2, 3, 10 };
            var btnTex = OrnateAssets.Button;
            var btnPriTex = OrnateAssets.ButtonPrimary;

            for (int i = 0; i < topBtns.Length; i++)
            {
                if (topBtns[i] == null) continue;
                Rectangle r = topBtns[i].DisplayRectangle;
                bool selected = (i < 4 && i == (int)_currentInputType) || (i == 4 && _chatLogWindowRef.IsChatLogVisible);
                bool pressed = _mobileChatPressed == hitIds[i];
                var rect = pressed ? new Rectangle(r.X + 1, r.Y + 1, Math.Max(1, r.Width - 2), Math.Max(1, r.Height - 2)) : r;

                var tex = selected && btnPriTex != null ? btnPriTex : btnTex;
                Color tint = selected ? new Color(255, 224, 152) : new Color(205, 194, 180);
                Color border = selected ? new Color(242, 198, 96) : new Color(132, 108, 66);

                if (tex != null)
                    spriteBatch.Draw(tex, rect, tint * (pressed ? 1f : 0.95f) * a);
                else
                    spriteBatch.Draw(pixel, rect, (selected ? new Color(128, 72, 22) : new Color(30, 26, 36)) * a);

                spriteBatch.Draw(pixel, new Rectangle(rect.X, rect.Y, rect.Width, 1), border * 0.85f * a);
                spriteBatch.Draw(pixel, new Rectangle(rect.X, rect.Bottom - 1, rect.Width, 1), border * 0.55f * a);
                spriteBatch.Draw(pixel, new Rectangle(rect.X, rect.Y, 1, rect.Height), border * 0.7f * a);
                spriteBatch.Draw(pixel, new Rectangle(rect.Right - 1, rect.Y, 1, rect.Height), border * 0.7f * a);

                OrnateDraw.TextCentered(spriteBatch, topLabels[i], rect, 11.5f,
                    selected ? Color.White : new Color(232, 220, 198), a, bold: selected);
            }

            // Ornate Close Button (X)
            OrnateWidgets.CloseButton(spriteBatch, MobileChatCloseRect, _mobileChatPressed == 100, a);

            // Recessed Ornate Input Box
            var inR = MobileChatInputRect;
            OrnateWidgets.InputFrame(spriteBatch, inR, _chatInput.IsFocused || _mobileChatPressed == 102, false, a);

            string rawVal = _chatInput?.Value ?? string.Empty;
            var cleanSb = new System.Text.StringBuilder(rawVal.Length);
            for (int i = 0; i < rawVal.Length; i++)
            {
                char ch = rawVal[i];
                if ((ch >= 32 && ch <= 126) || (ch >= 0x00A0 && ch <= 0x017F) || (ch >= 0x01A0 && ch <= 0x01B0) || (ch >= 0x1EA0 && ch <= 0x1EF9)) cleanSb.Append(ch);
            }
            string shown = cleanSb.Length > 0 ? cleanSb.ToString() : "Chạm vào đây để nhập tin nhắn...";
            Color txtCol = cleanSb.Length > 0 ? Color.White : OrnateStyle.TextMuted;
            OrnateDraw.TextLeft(spriteBatch, shown, new Rectangle(inR.X + 12, inR.Y, inR.Width - 22, inR.Height), 13.5f, txtCol, a);

            // Ornate Gold Primary GỬI (Send) Button
            var sendR = MobileChatSendRect;
            bool sendPressed = _mobileChatPressed == 101;
            OrnateWidgets.PrimaryButton(spriteBatch, sendR, "GỬI",
                new WidgetState(Hover: sendPressed, Pressed: sendPressed), a);
        }"""

src = src[:i_start] + new_mobile_chat_v40 + src[i_end + len(end_draw_s6_anchor):]
with open("Client.Main/Controls/UI/Game/Chat/ChatInputBoxControl.cs", "w", encoding="utf-8") as f:
    f.write(src)
print("[v4.0] Upgraded ChatInputBoxControl: bottom-left big touch chat with matching Hybrid Ornate UI!")

# 17g. MuAndroid/AndroidTextFieldControl.cs: Sleek Dark-Obsidian & Gold Native Android Input Bar
android_textfield_v40_cs = r'''using Android.App;
using Android.Content;
using Android.Graphics.Drawables;
using Android.Text;
using Android.Util;
using Android.Views;
using Android.Views.InputMethods;
using Android.Widget;
using Client.Main;
using Client.Main.Controls.UI;
using Microsoft.Xna.Framework.Input;
using System;
using AColor = Android.Graphics.Color;

namespace MuAndroid
{
    public class AndroidTextFieldControl : TextFieldControl
    {
        private static volatile bool _isDialogOpen;

        public override void OnFocus()
        {
            base.OnFocus();

            var activity = MainActivity.Instance;
            if (activity == null || activity.IsFinishing || activity.IsDestroyed)
                return;

            if (_isDialogOpen)
                return;

            _isDialogOpen = true;
            string initialLabel = Label ?? string.Empty;
            string initialPlaceholder = Placeholder ?? "Nhập nội dung...";
            string initialValue = Value ?? string.Empty;
            bool isPassword = MaskValue;
            bool isChat = !isPassword && initialLabel.StartsWith("Chat", StringComparison.OrdinalIgnoreCase);
            bool autoSubmitOnConfirm = !isPassword && (isChat || initialLabel.StartsWith("Thêm", StringComparison.OrdinalIgnoreCase));

            activity.RunOnUiThread(() =>
            {
                try
                {
                    ShowRefinedInputDialog(activity, initialLabel, initialPlaceholder, initialValue, isPassword, isChat, autoSubmitOnConfirm);
                }
                catch (Exception)
                {
                    _isDialogOpen = false;
                }
            });
        }

        private void ShowRefinedInputDialog(
            Activity activity,
            string titleText,
            string hintText,
            string initialValue,
            bool isPassword,
            bool isChat,
            bool autoSubmitOnConfirm)
        {
            float density = activity.Resources?.DisplayMetrics?.Density ?? 2.5f;
            int Dp(float dp) => (int)(dp * density + 0.5f);

            var dialog = new Dialog(activity);
            dialog.RequestWindowFeature((int)WindowFeatures.NoTitle);
            dialog.SetCancelable(true);
            dialog.SetCanceledOnTouchOutside(true);

            // Outer dark-obsidian ornate bar docked right above soft keyboard
            var root = new LinearLayout(activity)
            {
                Orientation = Orientation.Vertical
            };
            root.SetPadding(Dp(12), Dp(8), Dp(12), Dp(10));
            var rootBg = new GradientDrawable();
            rootBg.SetColor(AColor.ParseColor("#F2131019"));
            rootBg.SetCornerRadii(new float[] { Dp(14), Dp(14), Dp(14), Dp(14), 0, 0, 0, 0 });
            rootBg.SetStroke(Dp(1.5f), AColor.ParseColor("#C99B44"));
            root.Background = rootBg;

            // Optional sleek gold title row
            if (!string.IsNullOrWhiteSpace(titleText))
            {
                var titleView = new TextView(activity)
                {
                    Text = titleText
                };
                titleView.SetTextColor(AColor.ParseColor("#EBC776"));
                titleView.SetTextSize(ComplexUnitType.Sp, 12.5f);
                titleView.SetTypeface(null, Android.Graphics.TypefaceStyle.Bold);
                titleView.SetPadding(Dp(4), 0, Dp(4), Dp(6));
                root.AddView(titleView);
            }

            // Horizontal row: [ Dark Recessed EditText ] [ Cancel X ] [ Gold GỬI / XONG ]
            var row = new LinearLayout(activity)
            {
                Orientation = Orientation.Horizontal
            };
            row.SetGravity(GravityFlags.CenterVertical);

            var editText = new EditText(activity)
            {
                Text = initialValue,
                Hint = hintText
            };
            editText.SetSingleLine(true);
            editText.SetMaxLines(1);
            editText.SetTextColor(AColor.ParseColor("#FFF7E8"));
            editText.SetHintTextColor(AColor.ParseColor("#968B7A"));
            editText.SetTextSize(ComplexUnitType.Sp, 15f);
            editText.SetPadding(Dp(12), Dp(8), Dp(12), Dp(8));
            editText.SetMinHeight(Dp(42));

            var editBg = new GradientDrawable();
            editBg.SetColor(AColor.ParseColor("#FF1D1826"));
            editBg.SetCornerRadius(Dp(8));
            editBg.SetStroke(Dp(1f), AColor.ParseColor("#8F7038"));
            editText.Background = editBg;

            const ImeAction ImeFlagNoExtractUi = (ImeAction)0x10000000;
            if (isPassword)
            {
                editText.InputType = InputTypes.ClassText | InputTypes.TextVariationPassword;
                editText.ImeOptions = ImeAction.Done | ImeFlagNoExtractUi;
            }
            else
            {
                editText.InputType = InputTypes.ClassText | InputTypes.TextFlagCapSentences;
                editText.ImeOptions = (isChat ? ImeAction.Send : ImeAction.Done) | ImeFlagNoExtractUi;
            }

            if (initialValue.Length > 0)
                editText.SetSelection(initialValue.Length);

            var editLp = new LinearLayout.LayoutParams(0, Dp(42), 1f);
            row.AddView(editText, editLp);

            // Subtle Cancel button
            var cancelBtn = new Android.Widget.Button(activity)
            {
                Text = "Hủy"
            };
            cancelBtn.SetAllCaps(false);
            cancelBtn.SetTextColor(AColor.ParseColor("#D6CBB8"));
            cancelBtn.SetTextSize(ComplexUnitType.Sp, 13.5f);
            cancelBtn.SetPadding(Dp(10), 0, Dp(10), 0);
            var cancelBg = new GradientDrawable();
            cancelBg.SetColor(AColor.ParseColor("#FF2A2433"));
            cancelBg.SetCornerRadius(Dp(8));
            cancelBg.SetStroke(Dp(1f), AColor.ParseColor("#665A48"));
            cancelBtn.Background = cancelBg;
            var cancelLp = new LinearLayout.LayoutParams(Dp(56), Dp(42));
            cancelLp.LeftMargin = Dp(8);
            row.AddView(cancelBtn, cancelLp);

            // Royal Gold Confirm / Send button
            var confirmBtn = new Android.Widget.Button(activity)
            {
                Text = isChat ? "GỬI" : "XONG"
            };
            confirmBtn.SetAllCaps(false);
            confirmBtn.SetTextColor(AColor.ParseColor("#FFFFFF"));
            confirmBtn.SetTextSize(ComplexUnitType.Sp, 14f);
            confirmBtn.SetTypeface(null, Android.Graphics.TypefaceStyle.Bold);
            confirmBtn.SetPadding(Dp(12), 0, Dp(12), 0);
            var confirmBg = new GradientDrawable(
                GradientDrawable.Orientation.TopBottom,
                new int[] { AColor.ParseColor("#D89B38"), AColor.ParseColor("#9C6317") });
            confirmBg.SetCornerRadius(Dp(8));
            confirmBg.SetStroke(Dp(1f), AColor.ParseColor("#FFE08A"));
            confirmBtn.Background = confirmBg;
            var confirmLp = new LinearLayout.LayoutParams(Dp(78), Dp(42));
            confirmLp.LeftMargin = Dp(8);
            row.AddView(confirmBtn, confirmLp);

            root.AddView(row, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MatchParent, ViewGroup.LayoutParams.WrapContent));
            dialog.SetContentView(root);

            bool committed = false;

            void HideKeyboardAndDismiss()
            {
                try
                {
                    var imm = activity.GetSystemService(Context.InputMethodService) as InputMethodManager;
                    imm?.HideSoftInputFromWindow(editText.WindowToken, HideSoftInputFlags.None);
                }
                catch { }
                try { dialog.Dismiss(); } catch { }
            }

            void CommitAndClose()
            {
                if (committed) return;
                committed = true;
                string entered = editText.Text ?? string.Empty;
                HideKeyboardAndDismiss();
                MuGame.ScheduleOnMainThread(() =>
                {
                    Value = entered;
                    MoveCursorToEnd();
                    OnValueChanged();
                    if (autoSubmitOnConfirm && !string.IsNullOrWhiteSpace(entered))
                    {
                        OnEnterKeyPressed();
                    }
                    else
                    {
                        Blur();
                    }
                });
            }

            confirmBtn.Click += (_, _) => CommitAndClose();
            cancelBtn.Click += (_, _) =>
            {
                HideKeyboardAndDismiss();
                MuGame.ScheduleOnMainThread(() => Blur());
            };
            editText.EditorAction += (_, e) =>
            {
                if (e.ActionId == ImeAction.Send || e.ActionId == ImeAction.Done || e.ActionId == ImeAction.Unspecified)
                {
                    CommitAndClose();
                    e.Handled = true;
                }
            };
            dialog.DismissEvent += (_, _) =>
            {
                _isDialogOpen = false;
                if (!committed)
                    MuGame.ScheduleOnMainThread(() => Blur());
            };

            var win = dialog.Window;
            if (win != null)
            {
                win.SetBackgroundDrawable(new ColorDrawable(AColor.Transparent));
                win.SetGravity(GravityFlags.Bottom | GravityFlags.FillHorizontal);
                win.SetLayout(ViewGroup.LayoutParams.MatchParent, ViewGroup.LayoutParams.WrapContent);
                win.SetSoftInputMode(SoftInput.StateAlwaysVisible | SoftInput.AdjustResize);
                win.SetDimAmount(0.24f);
            }

            dialog.Show();
            editText.RequestFocus();
            editText.Post(() =>
            {
                try
                {
                    var imm = activity.GetSystemService(Context.InputMethodService) as InputMethodManager;
                    imm?.ShowSoftInput(editText, ShowFlags.Implicit);
                }
                catch { }
            });
        }

        public override void OnBlur()
        {
            base.OnBlur();
        }

        private void OnTextInput(object sender, TextInputEventArgs e)
        {
            bool textChanged = false;

            if (e.Character == '\r' || e.Key == Keys.Enter)
            {
                OnEnterKeyPressed();
                OnValueChanged();
                return;
            }
            else if (e.Character == '\b' || e.Key == Keys.Back)
            {
                if (_inputText.Length > 0)
                {
                    _inputText.Remove(_inputText.Length - 1, 1);
                    textChanged = true;
                }
            }
            else if (e.Character != '\0' && !char.IsControl(e.Character))
            {
                _inputText.Append(e.Character);
                textChanged = true;
            }

            if (textChanged)
            {
                UpdateScrollOffset();
                MoveCursorToEnd();
                OnValueChanged();
            }
        }
    }
}
'''

with open("MuAndroid/AndroidTextFieldControl.cs", "w", encoding="utf-8") as f:
    f.write(android_textfield_v40_cs)
print("[v4.0] Upgraded AndroidTextFieldControl: Sleek dark-obsidian & gold native Android input bar!")


# ==================================================================
# 18. v4.1: EMULATOR & AFK ANTI-DISCONNECT (TCP KEEPALIVE + 0x0E PING + KEEPSCREENON + WAKELOCK + AUTO-RECONNECT)
# ==================================================================

# 18a. ConnectionManager.cs: Enable aggressive TCP SO_KEEPALIVE (4s idle / 2s interval / 5 probes) on ALL sockets
with open("Client.Main/Networking/ConnectionManager.cs", "r", encoding="utf-8") as f:
    src = f.read()

old_nodelay = "try { newSocketConn.Socket.NoDelay = true; } catch { }"
new_nodelay = """try
                {
                    var sock = newSocketConn.Socket;
                    sock.NoDelay = true;
                    sock.SetSocketOption(SocketOptionLevel.Socket, SocketOptionName.KeepAlive, true);
                    sock.SetSocketOption(SocketOptionLevel.Tcp, SocketOptionName.TcpKeepAliveTime, 4);
                    sock.SetSocketOption(SocketOptionLevel.Tcp, SocketOptionName.TcpKeepAliveInterval, 2);
                    sock.SetSocketOption(SocketOptionLevel.Tcp, SocketOptionName.TcpKeepAliveRetryCount, 5);
                }
                catch { }"""
assert old_nodelay in src, "ConnectionManager NoDelay line not found"
src = src.replace(old_nodelay, new_nodelay, 1)

with open("Client.Main/Networking/ConnectionManager.cs", "w", encoding="utf-8") as f:
    f.write(src)
print("[v4.1] Enabled TCP SO_KEEPALIVE (4s/2s) in ConnectionManager.cs!")

# 18b. NetworkManager.cs: Periodic 4s encrypted ClientToServer.Ping (0x0E) heartbeat while InGame
with open("Client.Main/Networking/NetworkManager.cs", "r", encoding="utf-8") as f:
    src = f.read()

old_nm_cts = "        private CancellationTokenSource _managerCts;"
new_nm_cts = """        private CancellationTokenSource _managerCts;
        private CancellationTokenSource _heartbeatCts;"""
assert old_nm_cts in src, "NetworkManager _managerCts field not found"
src = src.replace(old_nm_cts, new_nm_cts, 1)

old_gs_start = """                gsConnection.Disconnected += HandleDisconnectAsync;
                _connectionManager.StartReceiving(_managerCts.Token);"""
new_gs_start = """                gsConnection.Disconnected += HandleDisconnectAsync;
                _connectionManager.StartReceiving(_managerCts.Token);
                StartGameHeartbeatLoop();"""
assert old_gs_start in src, "NetworkManager StartReceiving GS block not found"
src = src.replace(old_gs_start, new_gs_start, 1)

old_nm_disc = """        private ValueTask HandleDisconnectAsync()
        {
            var previousState = _currentState;"""
new_nm_disc = """        private void StopGameHeartbeatLoop()
        {
            var cts = Interlocked.Exchange(ref _heartbeatCts, null);
            if (cts != null)
            {
                try { cts.Cancel(); } catch { }
                try { cts.Dispose(); } catch { }
            }
        }

        private void StartGameHeartbeatLoop()
        {
            StopGameHeartbeatLoop();
            var linked = CancellationTokenSource.CreateLinkedTokenSource(_managerCts.Token);
            _heartbeatCts = linked;
            var token = linked.Token;

            _ = Task.Run(async () =>
            {
                while (!token.IsCancellationRequested)
                {
                    try
                    {
                        await Task.Delay(TimeSpan.FromSeconds(4), token).ConfigureAwait(false);
                        if (token.IsCancellationRequested) break;
                        if (!_connectionManager.IsConnected) break;

                        if (_currentState == ClientConnectionState.InGame)
                        {
                            uint tick = unchecked((uint)Environment.TickCount64);
                            ushort spd = _characterState?.AttackSpeed ?? 0;
                            ushort mspd = _characterState?.MagicSpeed ?? 0;
                            await MUnique.OpenMU.Network.Packets.ClientToServer.ConnectionExtensions
                                .SendPingAsync(_connectionManager.Connection, tick, spd, mspd)
                                .ConfigureAwait(false);
                        }
                    }
                    catch (OperationCanceledException)
                    {
                        break;
                    }
                    catch (Exception ex)
                    {
                        _logger.LogDebug(ex, "GameServer keepalive ping skipped.");
                    }
                }
            }, token);
        }

        private ValueTask HandleDisconnectAsync()
        {
            StopGameHeartbeatLoop();
            var previousState = _currentState;"""
assert old_nm_disc in src, "NetworkManager HandleDisconnectAsync not found"
src = src.replace(old_nm_disc, new_nm_disc, 1)

with open("Client.Main/Networking/NetworkManager.cs", "w", encoding="utf-8") as f:
    f.write(src)
print("[v4.1] Added 4s encrypted ClientToServer.Ping (0x0E) heartbeat to NetworkManager.cs!")

# 18c. MuAndroid/AndroidManifest.xml: Add WAKE_LOCK permission for emulator/AFK background socket stability
with open("MuAndroid/AndroidManifest.xml", "r", encoding="utf-8") as f:
    src = f.read()

if "android.permission.WAKE_LOCK" not in src:
    src = src.replace(
        '<uses-permission android:name="android.permission.ACCESS_NETWORK_STATE" />',
        '<uses-permission android:name="android.permission.ACCESS_NETWORK_STATE" />\n  <uses-permission android:name="android.permission.WAKE_LOCK" />',
        1
    )
with open("MuAndroid/AndroidManifest.xml", "w", encoding="utf-8") as f:
    f.write(src)
print("[v4.1] Added WAKE_LOCK permission to AndroidManifest.xml!")

# 18d. MuAndroid/MainActivity.cs: KeepScreenOn + Partial WakeLock so emulators/Android never suspend idle sockets
with open("MuAndroid/MainActivity.cs", "r", encoding="utf-8") as f:
    src = f.read()

old_ma_fields = """        private Client.Main.MuGame _game;
        private View _view;"""
new_ma_fields = """        private Client.Main.MuGame _game;
        private View _view;
        private PowerManager.WakeLock _wakeLock;

        private void EnsureKeepAwake()
        {
            try
            {
                Window?.AddFlags(WindowManagerFlags.KeepScreenOn);
            }
            catch { }

            try
            {
                if (_wakeLock == null)
                {
                    var pm = GetSystemService(PowerService) as PowerManager;
                    _wakeLock = pm?.NewWakeLock(WakeLockFlags.Partial, "MuPhuongHoang::GameKeepAlive");
                    if (_wakeLock != null)
                        _wakeLock.SetReferenceCounted(false);
                }
                if (_wakeLock != null && !_wakeLock.IsHeld)
                    _wakeLock.Acquire();
            }
            catch { }
        }"""
assert old_ma_fields in src, "MainActivity fields not found"
src = src.replace(old_ma_fields, new_ma_fields, 1)

old_ma_run = """                HideSystemUI();

                _game.Run();"""
new_ma_run = """                HideSystemUI();
                EnsureKeepAwake();

                _game.Run();"""
assert old_ma_run in src, "MainActivity _game.Run() block not found"
src = src.replace(old_ma_run, new_ma_run, 1)

old_ma_resume = """        protected override void OnResume()
        {
            base.OnResume();
            try { HideSystemUI(); } catch { }
        }"""
new_ma_resume = """        protected override void OnResume()
        {
            base.OnResume();
            try { HideSystemUI(); } catch { }
            EnsureKeepAwake();
        }"""
assert old_ma_resume in src, "MainActivity OnResume not found"
src = src.replace(old_ma_resume, new_ma_resume, 1)

old_ma_destroy = """        protected override void OnDestroy()
        {
            base.OnDestroy();"""
new_ma_destroy = """        protected override void OnDestroy()
        {
            try
            {
                if (_wakeLock != null && _wakeLock.IsHeld)
                    _wakeLock.Release();
                _wakeLock?.Dispose();
                _wakeLock = null;
            }
            catch { }
            base.OnDestroy();"""
assert old_ma_destroy in src, "MainActivity OnDestroy not found"
src = src.replace(old_ma_destroy, new_ma_destroy, 1)

with open("MuAndroid/MainActivity.cs", "w", encoding="utf-8") as f:
    f.write(src)
print("[v4.1] Added KeepScreenOn + Partial WakeLock to MainActivity.cs!")

# 18e. MuGame.cs: Disable InactiveSleepTime throttling on Android / Emulators when focus shifts
with open("Client.Main/MuGame.cs", "r", encoding="utf-8") as f:
    src = f.read()

old_mg_android = """                IsFixedTimeStep = false;
                TargetElapsedTime = TimeSpan.FromMilliseconds(16.67);"""
new_mg_android = """                IsFixedTimeStep = false;
                InactiveSleepTime = TimeSpan.Zero;
                TargetElapsedTime = TimeSpan.FromMilliseconds(16.67);"""
assert old_mg_android in src, "MuGame Android timestep block not found"
src = src.replace(old_mg_android, new_mg_android, 1)

with open("Client.Main/MuGame.cs", "w", encoding="utf-8") as f:
    f.write(src)
print("[v4.1] Disabled InactiveSleepTime throttling in MuGame.cs!")

# 18f. LoginScene.cs: Reconnect cleanly instead of force-exiting the app on connection drop
with open("Client.Main/Scenes/LoginScene.cs", "r", encoding="utf-8") as f:
    src = f.read()

old_login_exit = """                    if (!Controls.OfType<MessageWindow>().Any(mw => mw.Text.Contains("Connection lost")))
                    {
                        MessageWindow msg = MessageWindow.Show("Connection lost to the server.");
                        if (msg != null)
                        {
                            msg.Closed += (s, e) =>
                            {
                                _logger.LogInformation("Closing game after connection lost message.");
#if !IOS
                                MuGame.ScheduleOnMainThread(() => MuGame.Instance.Exit());
#endif
                            };
                        }
                        else
                        {
                            _logger.LogError("Failed to show MessageWindow for connection lost. Exiting game directly.");
#if !IOS
                            MuGame.ScheduleOnMainThread(() => MuGame.Instance.Exit());
#endif
                        }
                    }"""
new_login_reconnect = """                    if (!Controls.OfType<MessageWindow>().Any(mw => mw.Text.Contains("kết nối") || mw.Text.Contains("Connection lost")))
                    {
                        MessageWindow msg = MessageWindow.Show("Mất kết nối máy chủ. Chạm OK để kết nối lại.");
                        if (msg != null)
                        {
                            msg.Closed += (s, e) =>
                            {
                                _logger.LogInformation("Reconnecting to Connect Server after disconnect notice.");
                                _ = _networkManager?.ForceReconnectToConnectServerAsync();
                            };
                        }
                        else
                        {
                            _ = _networkManager?.ForceReconnectToConnectServerAsync();
                        }
                    }"""
assert old_login_exit in src, "LoginScene connection lost exit block not found"
src = src.replace(old_login_exit, new_login_reconnect, 1)

with open("Client.Main/Scenes/LoginScene.cs", "w", encoding="utf-8") as f:
    f.write(src)
print("[v4.1] LoginScene now reconnects cleanly instead of force-closing the app!")

# 18g. GameScene.cs: Subscribe to ConnectionStateChanged so unexpected real disconnects show clean recovery dialog
with open("Client.Main/Scenes/GameScene.cs", "r", encoding="utf-8") as f:
    src = f.read()

old_gs_sub = "            MuGame.Network.LogoutResponseReceived += _pauseMenu.HandleServerLogout;"
new_gs_sub = """            MuGame.Network.LogoutResponseReceived += _pauseMenu.HandleServerLogout;
            MuGame.Network.LogoutResponseReceived += HandleGameLogoutRequested;
            MuGame.Network.ConnectionStateChanged += HandleGameConnectionStateChanged;"""
assert old_gs_sub in src, "GameScene LogoutResponseReceived subscribe not found"
src = src.replace(old_gs_sub, new_gs_sub, 1)

old_gs_unsub = """            if (MuGame.Network != null && _pauseMenu != null)
                MuGame.Network.LogoutResponseReceived -= _pauseMenu.HandleServerLogout;"""
new_gs_unsub = """            if (MuGame.Network != null)
            {
                if (_pauseMenu != null)
                    MuGame.Network.LogoutResponseReceived -= _pauseMenu.HandleServerLogout;
                MuGame.Network.LogoutResponseReceived -= HandleGameLogoutRequested;
                MuGame.Network.ConnectionStateChanged -= HandleGameConnectionStateChanged;
            }"""
assert old_gs_unsub in src, "GameScene Dispose unsubscribe not found"
src = src.replace(old_gs_unsub, new_gs_unsub, 1)

old_gs_dispose_marker = "        public override void Dispose()"
new_gs_disc_handler = """        private bool _disconnectDialogShown;
        private bool _intentionalLogout;

        private void HandleGameLogoutRequested(object sender, MUnique.OpenMU.Network.Packets.LogOutType type)
        {
            _intentionalLogout = true;
        }

        private void HandleGameConnectionStateChanged(object sender, ClientConnectionState newState)
        {
            if (newState != ClientConnectionState.Disconnected || _intentionalLogout)
                return;

            MuGame.ScheduleOnMainThread(() =>
            {
                if (_disconnectDialogShown || _intentionalLogout || MuGame.Instance.ActiveScene != this)
                    return;
                _disconnectDialogShown = true;
                var dlg = MessageWindow.Show("Mất kết nối máy chủ. Chạm OK để quay về màn hình đăng nhập.");
                if (dlg != null)
                {
                    dlg.Closed += (_, _) => MuGame.ScheduleOnMainThread(() => MuGame.Instance.ChangeScene<LoginScene>());
                }
                else
                {
                    MuGame.Instance.ChangeScene<LoginScene>();
                }
            });
        }

        public override void Dispose()"""
assert old_gs_dispose_marker in src, "GameScene Dispose marker not found"
src = src.replace(old_gs_dispose_marker, new_gs_disc_handler, 1)

with open("Client.Main/Scenes/GameScene.cs", "w", encoding="utf-8") as f:
    f.write(src)
print("[v4.1] Added clean disconnect recovery notice to GameScene.cs!")


# ==================================================================
# 19. v4.2: ALLOW CASTING LEARNED SKILLS AT LEVEL 1 AFTER RESET (NO LEVEL GATE)
# ==================================================================

# 19a. SkillManager.cs: Remove client-side RequiredLevel block in CanUseSkill & GetUnmetDemand
with open("Client.Main/Core/Client/SkillManager.cs", "r", encoding="utf-8") as f:
    src = f.read()

old_can_use_lv = """            // --- Level requirement ---
            if (def.RequiredLevel > 0 && state.Level < def.RequiredLevel)
                return (false, $"Requires level {def.RequiredLevel}");"""
new_can_use_lv = """            // --- Level requirement bypassed after Reset: learned skills usable at Lv 1 ---"""
assert old_can_use_lv in src, "SkillManager CanUseSkill RequiredLevel block not found"
src = src.replace(old_can_use_lv, new_can_use_lv, 1)

old_unmet_lv = """            if (def.RequiredLevel > 0 && state.Level < def.RequiredLevel)
            {
                required = def.RequiredLevel;
                return SkillDemand.Level;
            }"""
new_unmet_lv = """            // Learned skills are usable at Lv 1 after Reset (no level gate)."""
assert old_unmet_lv in src, "SkillManager GetUnmetDemand RequiredLevel block not found"
src = src.replace(old_unmet_lv, new_unmet_lv, 1)

with open("Client.Main/Core/Client/SkillManager.cs", "w", encoding="utf-8") as f:
    f.write(src)
print("[v4.2] Removed client-side RequiredLevel block on learned skills in SkillManager.cs!")

# 19b. SkillSelectionPanel.cs & SkillSlotControl.cs: Don't show red RequiredLevel on learned skill tooltip
with open("Client.Main/Controls/UI/Game/Skills/SkillSelectionPanel.cs", "r", encoding="utf-8") as f:
    src = f.read()
src = src.replace('Requirement("Level", definition.RequiredLevel, _state?.Level ?? 0);',
                  '// Learned skills usable at Lv 1 after Reset', 1)
with open("Client.Main/Controls/UI/Game/Skills/SkillSelectionPanel.cs", "w", encoding="utf-8") as f:
    f.write(src)

with open("Client.Main/Controls/UI/Game/Skills/SkillSlotControl.cs", "r", encoding="utf-8") as f:
    src = f.read()
src = src.replace('if (skillDef.RequiredLevel > 0)\n                    tooltip += $"\\nRequired Lv: {skillDef.RequiredLevel}";',
                  '// Learned skills usable at Lv 1 after Reset', 1)
with open("Client.Main/Controls/UI/Game/Skills/SkillSlotControl.cs", "w", encoding="utf-8") as f:
    f.write(src)
print("[v4.2] Cleaned RequiredLevel display from learned skill tooltips!")


# ==================================================================
# 20. v4.3: LDPLAYER / EMULATOR 5s FREEZE FIX (EMULATOR VSYNC BYPASS + 1.2s COMPOSITOR PULSE)
# ==================================================================

# 20a. Constants.cs: Add IsAndroidEmulator runtime flag
with open("Client.Main/Constants.cs", "r", encoding="utf-8") as f:
    src = f.read()

old_const = "        public static bool MOBILE_STRETCH_SCREEN = false;"
new_const = """        public static bool MOBILE_STRETCH_SCREEN = false;
        public static bool IsAndroidEmulator = false;"""
assert old_const in src, "Constants.MOBILE_STRETCH_SCREEN not found"
src = src.replace(old_const, new_const, 1)

with open("Client.Main/Constants.cs", "w", encoding="utf-8") as f:
    f.write(src)
print("[v4.3] Added Constants.IsAndroidEmulator flag!")

# 20b. MuGame.cs: On Android emulators (LDPlayer/BlueStacks/Nox/MuMu), disable blocking VSync wait & pace 60FPS via CPU timer
with open("Client.Main/MuGame.cs", "r", encoding="utf-8") as f:
    src = f.read()

old_mg_vsync = """            if (OperatingSystem.IsAndroid())
            {
                _graphics.IsFullScreen = true;
                _graphics.SupportedOrientations = DisplayOrientation.LandscapeLeft | DisplayOrientation.LandscapeRight;
                _graphics.SynchronizeWithVerticalRetrace = true;
                // Screen size will be configured in Initialize() using GraphicsAdapter
                IsFixedTimeStep = false;
                InactiveSleepTime = TimeSpan.Zero;
                TargetElapsedTime = TimeSpan.FromMilliseconds(16.67);
            }"""

new_mg_vsync = """            if (OperatingSystem.IsAndroid())
            {
                _graphics.IsFullScreen = true;
                _graphics.SupportedOrientations = DisplayOrientation.LandscapeLeft | DisplayOrientation.LandscapeRight;
                // On PC Android emulators (LDPlayer/BlueStacks/Nox/MuMu), SurfaceFlinger VSync stalls after ~5s of no input.
                // Disabling blocking VSync on emulators and pacing 60FPS with fixed timestep keeps rendering alive 24/7 while AFK.
                _graphics.SynchronizeWithVerticalRetrace = !Constants.IsAndroidEmulator;
                IsFixedTimeStep = Constants.IsAndroidEmulator;
                InactiveSleepTime = TimeSpan.Zero;
                TargetElapsedTime = TimeSpan.FromMilliseconds(16.67);
            }"""
assert old_mg_vsync in src, "MuGame Android VSync block not found"
src = src.replace(old_mg_vsync, new_mg_vsync, 1)

with open("Client.Main/MuGame.cs", "w", encoding="utf-8") as f:
    f.write(src)
print("[v4.3] Configured emulator-safe non-blocking 60FPS pacing in MuGame.cs!")

# 20c. MuAndroid/MainActivity.cs: Detect LDPlayer/Emulators + 1x1 Invisible Compositor Pulse every 1.2s + SurfaceView KeepScreenOn
with open("MuAndroid/MainActivity.cs", "r", encoding="utf-8") as f:
    src = f.read()

old_ma_wakelock = """        private PowerManager.WakeLock _wakeLock;

        private void EnsureKeepAwake()"""

new_ma_wakelock = """        private PowerManager.WakeLock _wakeLock;
        private View _keepAlivePixel;
        private Handler _keepAliveHandler;
        private bool _keepAlivePulseRunning;
        private bool _keepAliveToggle;

        private static bool DetectEmulator()
        {
            try
            {
                // Detect LDPlayer / VirtualBox / QEMU / Nox / BlueStacks even when Build.Model spoofs a Samsung phone
                string[] emuPaths =
                {
                    "/dev/vboxguest",
                    "/dev/vboxuser",
                    "/dev/qemu_pipe",
                    "/dev/goldfish_pipe",
                    "/sys/qemu_trace",
                    "/system/bin/ldinit",
                    "/system/lib/libldutils.so",
                    "/system/lib64/libldutils.so",
                    "/system/bin/nox-prop",
                    "/system/bin/bstfolderd"
                };
                for (int i = 0; i < emuPaths.Length; i++)
                {
                    if (File.Exists(emuPaths[i]))
                        return true;
                }

                string combined = $"{Build.Fingerprint} {Build.Model} {Build.Manufacturer} {Build.Hardware} {Build.Product} {Build.Brand} {Build.Board} {Build.Device}".ToLowerInvariant();
                string[] markers = { "generic", "emulator", "vbox", "goldfish", "ranchu", "ldplayer", "bluestacks", "nox", "mumu", "ttvm", "genymotion", "sdk_gphone" };
                for (int i = 0; i < markers.Length; i++)
                {
                    if (combined.Contains(markers[i]))
                        return true;
                }
            }
            catch { }
            return false;
        }

        private void StartCompositorKeepAlivePulse()
        {
            if (_keepAlivePulseRunning)
                return;
            _keepAlivePulseRunning = true;

            try
            {
                if (_keepAlivePixel == null)
                {
                    _keepAlivePixel = new View(this)
                    {
                        Clickable = false,
                        Focusable = false,
                        Alpha = 0.01f
                    };
                    _keepAlivePixel.SetBackgroundColor(Android.Graphics.Color.Argb(2, 0, 0, 0));
                    AddContentView(_keepAlivePixel, new ViewGroup.LayoutParams(1, 1));
                }

                _keepAliveHandler ??= new Handler(Looper.MainLooper);
                ScheduleKeepAliveTick();
            }
            catch { }
        }

        private void ScheduleKeepAliveTick()
        {
            if (!_keepAlivePulseRunning || IsFinishing || IsDestroyed)
                return;

            _keepAliveHandler?.PostDelayed(() =>
            {
                if (!_keepAlivePulseRunning || IsFinishing || IsDestroyed)
                    return;

                try
                {
                    // Gentle 1x1 transparent View alpha flip every 1.2s forces Android ViewRootImpl +
                    // LDPlayer's virtual SurfaceFlinger compositor to stay awake past the 5s idle cutoff.
                    _keepAliveToggle = !_keepAliveToggle;
                    if (_keepAlivePixel != null)
                    {
                        _keepAlivePixel.Alpha = _keepAliveToggle ? 0.01f : 0.02f;
                        _keepAlivePixel.Invalidate();
                    }
                    if (_view != null)
                    {
                        _view.KeepScreenOn = true;
                        _view.PostInvalidate();
                    }
                    Window?.DecorView?.PostInvalidateOnAnimation();
                    EnsureKeepAwake();
                }
                catch { }

                ScheduleKeepAliveTick();
            }, 1200);
        }

        private void EnsureKeepAwake()"""
assert old_ma_wakelock in src, "MainActivity _wakeLock anchor not found"
src = src.replace(old_ma_wakelock, new_ma_wakelock, 1)

old_ma_game_new = """                _game = new Client.Main.MuGame();"""
new_ma_game_new = """                Client.Main.Constants.IsAndroidEmulator = DetectEmulator();
                SaveCrashLog($"Detected Emulator: {Client.Main.Constants.IsAndroidEmulator} ({Build.Manufacturer} / {Build.Model} / {Build.Hardware})");
                _game = new Client.Main.MuGame();"""
assert old_ma_game_new in src, "MainActivity new MuGame anchor not found"
src = src.replace(old_ma_game_new, new_ma_game_new, 1)

old_ma_set_view = """                _view = (View)_game.Services.GetService(typeof(View));
                SetContentView(_view);

                // IMPORTANT: Configure immersive mode AFTER SetContentView
                // This ensures the DecorView is fully initialized
                HideSystemUI();
                EnsureKeepAwake();"""
new_ma_set_view = """                _view = (View)_game.Services.GetService(typeof(View));
                if (_view != null)
                    _view.KeepScreenOn = true;
                SetContentView(_view);

                // IMPORTANT: Configure immersive mode AFTER SetContentView
                // This ensures the DecorView is fully initialized
                HideSystemUI();
                EnsureKeepAwake();
                StartCompositorKeepAlivePulse();"""
assert old_ma_set_view in src, "MainActivity SetContentView anchor not found"
src = src.replace(old_ma_set_view, new_ma_set_view, 1)

old_ma_resume_v43 = """        protected override void OnResume()
        {
            base.OnResume();
            try { HideSystemUI(); } catch { }
            EnsureKeepAwake();
        }"""
new_ma_resume_v43 = """        protected override void OnResume()
        {
            base.OnResume();
            try { HideSystemUI(); } catch { }
            EnsureKeepAwake();
            StartCompositorKeepAlivePulse();
        }

        public override void OnWindowFocusChanged(bool hasFocus)
        {
            base.OnWindowFocusChanged(hasFocus);
            if (hasFocus)
            {
                try { HideSystemUI(); } catch { }
                EnsureKeepAwake();
            }
        }"""
assert old_ma_resume_v43 in src, "MainActivity OnResume v43 anchor not found"
src = src.replace(old_ma_resume_v43, new_ma_resume_v43, 1)

old_ma_destroy_v43 = """        protected override void OnDestroy()
        {
            try
            {"""
new_ma_destroy_v43 = """        protected override void OnDestroy()
        {
            _keepAlivePulseRunning = false;
            try { _keepAliveHandler?.RemoveCallbacksAndMessages(null); } catch { }
            try
            {"""
assert old_ma_destroy_v43 in src, "MainActivity OnDestroy v43 anchor not found"
src = src.replace(old_ma_destroy_v43, new_ma_destroy_v43, 1)

with open("MuAndroid/MainActivity.cs", "w", encoding="utf-8") as f:
    f.write(src)
print("[v4.3] Added LDPlayer detection + 1.2s Compositor Keep-Alive Pulse to MainActivity.cs!")

