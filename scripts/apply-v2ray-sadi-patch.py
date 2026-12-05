from pathlib import Path

root = Path("upstream/V2rayNG/app/src/main")
vm = root / "java/com/v2ray/ang/vm/MainViewModel.kt"
manager = root / "java/com/v2ray/ang/handler/AngConfigManager.kt"
contract = root / "java/com/v2ray/ang/ui/mobile/main/MainContract.kt"
topbar = root / "java/com/v2ray/ang/ui/mobile/main/component/MainTopBar.kt"
strings = root / "res/values/strings.xml"

def replace_once(path, old, new):
    data = path.read_text()
    if old not in data:
        raise SystemExit(f"Patch anchor not found in {path}: {old[:100]!r}")
    path.write_text(data.replace(old, new, 1))

replace_once(contract,
    "    data object UpdateSubscriptions : MainAction\n",
    "    data object UpdateSubscriptions : MainAction\n    data object GetPublicConfig : MainAction\n")

replace_once(vm,
    "            MainAction.UpdateSubscriptions -> importConfigViaSub(uiState.value.selectedGroupId)\n",
    "            MainAction.UpdateSubscriptions -> importConfigViaSub(uiState.value.selectedGroupId)\n            MainAction.GetPublicConfig -> getPublicConfig()\n")

new_function = ''' 
    private fun getPublicConfig() {
        launchLoading {
            withContext(ioDispatcher) {
                try {
                    val feeds = listOf(
                        Triple(PUBLIC_CURATED_SUBSCRIPTION_ID, PUBLIC_CURATED_SUBSCRIPTION_URL, "V2ray Sadi - Curated"),
                        Triple(PUBLIC_FALLBACK_SUBSCRIPTION_ID, PUBLIC_FALLBACK_SUBSCRIPTION_URL, "V2ray Sadi - Backup")
                    )
                    var totalConfigCount = 0
                    var totalSuccessCount = 0
                    var totalFailureCount = 0
                    var totalSkipCount = 0

                    for ((subscriptionId, subscriptionUrl, title) in feeds) {
                        val item = decodeSubscription(subscriptionId) ?: SubscriptionItem()
                        item.remarks = title
                        item.url = subscriptionUrl
                        item.enabled = true
                        MmkvManager.encodeSubscription(subscriptionId, item)

                        val result = AngConfigManager.updateConfigViaSub(
                            SubscriptionCache(subscriptionId, item)
                        )
                        totalConfigCount += result.configCount
                        totalSuccessCount += result.successCount
                        totalFailureCount += result.failureCount
                        totalSkipCount += result.skipCount
                        if (result.configCount > 0) break
                    }

                    if (totalConfigCount > 0) {
                        setupGroupTab(forceRefresh = true).join()
                        subscriptionIdChanged(PUBLIC_CURATED_SUBSCRIPTION_ID)
                        selectedGroupLoadJob?.join()
                        autoSelectBestServer()
                        toast(getString(
                            R.string.title_update_subscription_result,
                            totalConfigCount,
                            totalSuccessCount,
                            totalFailureCount,
                            totalSkipCount
                        ))
                    } else {
                        toastError(R.string.toast_failure)
                    }
                } catch (cancelled: CancellationException) {
                    throw cancelled
                } catch (error: Exception) {
                    LogUtil.e(AppConfig.TAG, "Failed to fetch public VMess/SS configs", error)
                    toastError(R.string.toast_failure)
                }
            }
        }
    }

'''
replace_once(vm,
    "    private fun importConfigViaSub(subId: String) {\n",
    new_function + "    private fun importConfigViaSub(subId: String) {\n")

replace_once(vm,
    "class MainViewModel(\n",
    'private const val PUBLIC_CURATED_SUBSCRIPTION_ID = "v2ray-sadi-vmess"\nprivate const val PUBLIC_FALLBACK_SUBSCRIPTION_ID = "v2ray-sadi-ss"\nprivate const val PUBLIC_CURATED_SUBSCRIPTION_URL = "https://radarhub.top/v2ray.txt"\nprivate const val PUBLIC_FALLBACK_SUBSCRIPTION_URL = "https://raw.githubusercontent.com/morpheusadam/v2ray-config/main/subs/bundles/mini.txt"\n\nclass MainViewModel(\n')

replace_once(topbar,
    "import androidx.compose.material3.MaterialTheme\n",
    "import androidx.compose.material3.MaterialTheme\nimport androidx.compose.material3.Text\nimport androidx.compose.material3.TextButton\n")

replace_once(topbar,
    "            if (!showSearch) {\n                IconButton(onClick = { onSearchToggle(true) }) {\n",
    '''            if (!showSearch) {
                TextButton(onClick = { onAction(MainAction.GetPublicConfig) }) {
                    Text(stringResource(R.string.get_public_config))
                }
                TextButton(onClick = { onMoreMenuAction(MainMoreMenuAction.DeleteInvalid) }) {
                    Text(stringResource(R.string.remove_failed_configs))
                }
                IconButton(onClick = { onSearchToggle(true) }) {
''')

replace_once(strings,
    '    <string name="app_name" translatable="false">v2rayNG</string>\n',
    '    <string name="app_name" translatable="false">V2ray Sadi</string>\n    <string name="get_public_config">Get Config</string>\n    <string name="remove_failed_configs">Clean Failed</string>\n')

replace_once(vm,
    """    fun removeServerAndRefresh(guid: String) {
        if (guid == uiState.value.selectedGuid) {
            toast(R.string.toast_action_not_allowed)
            return
        }
        viewModelScope.launch(ioDispatcher) {
            removeServer(guid)
            cacheMutex.withLock { groupDataCache.clear() }
            setupGroupTab(forceRefresh = true).join()
        }
    }
""",
    """    fun removeServerAndRefresh(guid: String) {
        if (guid.isBlank()) return
        viewModelScope.launch(ioDispatcher) {
            try {
                if (guid == uiState.value.selectedGuid) {
                    setSelectServer("")
                    _uiState.update { it.copy(selectedGuid = null) }
                }
                removeServer(guid)
                cacheMutex.withLock { groupDataCache.clear() }
                setupGroupTab(forceRefresh = true).join()
                if (getSelectServer().isNullOrBlank()) {
                    currentServers().firstOrNull()?.guid?.let(::updateSelectedGuid)
                }
                toast(getString(R.string.title_del_config_count, 1))
            } catch (cancelled: CancellationException) {
                throw cancelled
            } catch (error: Exception) {
                LogUtil.e(AppConfig.TAG, "Delete profile failed", error)
                toastError(R.string.toast_failure)
            }
        }
    }
""")

# Generate both legacy launcher bitmaps and Android adaptive-icon foreground assets.
from PIL import Image, ImageDraw
icon_size = 512
icon_source = Image.new("RGB", (icon_size, icon_size), "#071A2E")
draw = ImageDraw.Draw(icon_source)
draw.rounded_rectangle((18, 18, 494, 494), radius=112, fill="#0B2744", outline="#1BD5C8", width=10)
draw.ellipse((106, 106, 406, 406), outline="#1BD5C8", width=22)
draw.arc((130, 130, 382, 382), start=205, end=335, fill="#FFFFFF", width=20)
draw.line([(176, 176), (256, 350), (336, 176)], fill="#FFFFFF", width=34, joint="curve")
draw.ellipse((226, 226, 286, 286), fill="#1BD5C8")

foreground = Image.new("RGBA", (432, 432), (0, 0, 0, 0))
fg = ImageDraw.Draw(foreground)
fg.ellipse((72, 72, 360, 360), outline="#1BD5C8", width=22)
fg.arc((94, 94, 338, 338), start=205, end=335, fill="#FFFFFF", width=20)
fg.line([(138, 132), (216, 316), (294, 132)], fill="#FFFFFF", width=34, joint="curve")
fg.ellipse((188, 188, 244, 244), fill="#1BD5C8")

resource_root = root / "res"
(resource_root / "values").mkdir(parents=True, exist_ok=True)
(resource_root / "values/v2ray_sadi_colors.xml").write_text(
    '<?xml version="1.0" encoding="utf-8"?>\n'
    '<resources><color name="v2ray_sadi_icon_background">#071A2E</color></resources>\n'
)
adaptive = '''<?xml version="1.0" encoding="utf-8"?>
<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">
    <background android:drawable="@color/v2ray_sadi_icon_background" />
    <foreground android:drawable="@mipmap/ic_launcher_foreground" />
    <monochrome android:drawable="@mipmap/ic_launcher_foreground" />
</adaptive-icon>
'''
adaptive_dir = resource_root / "mipmap-anydpi-v26"
adaptive_dir.mkdir(parents=True, exist_ok=True)
(adaptive_dir / "ic_launcher.xml").write_text(adaptive)
(adaptive_dir / "ic_launcher_round.xml").write_text(adaptive)

for density, pixels in {"mdpi": 48, "hdpi": 72, "xhdpi": 96, "xxhdpi": 144, "xxxhdpi": 192}.items():
    resource_dir = resource_root / f"mipmap-{density}"
    resource_dir.mkdir(parents=True, exist_ok=True)
    icon_source.resize((pixels, pixels), Image.Resampling.LANCZOS).save(resource_dir / "ic_launcher.png", format="PNG", optimize=True)
    icon_source.resize((pixels, pixels), Image.Resampling.LANCZOS).save(resource_dir / "ic_launcher_round.png", format="PNG", optimize=True)
    fg_pixels = {"mdpi": 108, "hdpi": 162, "xhdpi": 216, "xxhdpi": 324, "xxxhdpi": 432}[density]
    foreground.resize((fg_pixels, fg_pixels), Image.Resampling.LANCZOS).save(resource_dir / "ic_launcher_foreground.png", format="PNG", optimize=True)
icon_source.save(root / "ic_launcher-web.png", format="PNG", optimize=True)


# --- V2ray Sadi glass dashboard and smart server selection ---
theme = root / "java/com/v2ray/ang/ui/mobile/compose/Theme.kt"
screen = root / "java/com/v2ray/ang/ui/mobile/main/component/MainScreen.kt"
bottom = root / "java/com/v2ray/ang/ui/mobile/main/component/MainBottomBar.kt"
menu = root / "java/com/v2ray/ang/ui/mobile/main/component/MainImportMenu.kt"
tv_topbar = root / "java/com/v2ray/ang/ui/tv/main/TvMainTopBar.kt"

replace_once(contract,
    "    data object GetPublicConfig : MainAction\n",
    "    data object GetPublicConfig : MainAction\n    data object AutoSelectBest : MainAction\n")

replace_once(vm,
    "            MainAction.GetPublicConfig -> getPublicConfig()\n",
    "            MainAction.GetPublicConfig -> getPublicConfig()\n            MainAction.AutoSelectBest -> autoSelectBestServer()\n")

replace_once(vm,
    "    private var bulkTestJob: Job? = null\n",
    "    private var bulkTestJob: Job? = null\n    private var autoSelectBestAfterTest = false\n")

replace_once(manager,
    "    /**\n     * Parses the configuration via a subscription.\n",
    """    /**
     * Keep only successful real-ping results, ranked by the lowest latency.
     * Failed and untested profiles are excluded from the curated list.
     */
    fun keepBestServers(subId: String, limit: Int): Int {
        val all = MmkvManager.decodeServerList(subId)
        val ranked = all.mapNotNull { guid ->
            val delay = MmkvManager.decodeServerAffiliationInfo(guid)?.testDelayMillis ?: 0L
            if (delay > 0L) guid to delay else null
        }.sortedBy { it.second }
        val keep = ranked.take(limit.coerceAtLeast(1)).map { it.first }
        val keepSet = keep.toHashSet()
        val remove = all.filterNot { it in keepSet }
        if (remove.isNotEmpty()) MmkvManager.removeServers(remove, subId)
        MmkvManager.encodeServerList(keep.toMutableList(), subId)
        return keep.size
    }

    /**
     * Parses the configuration via a subscription.
""")

replace_once(vm,
    "    fun testAllRealPing(onlyTcp: Boolean = false) {\n",
    """    private fun autoSelectBestServer() {
        if (currentServers().isEmpty()) {
            toastError(R.string.toast_failure)
            return
        }
        autoSelectBestAfterTest = true
        testAllRealPing()
    }

    fun testAllRealPing(onlyTcp: Boolean = false) {
""")

replace_once(vm,
    """    private fun onTestsFinished(requestId: String) {
        if (testRequests.completeBulk(requestId) == null) return
        resetTestStatus()
""",
    """    private fun onTestsFinished(requestId: String) {
        if (testRequests.completeBulk(requestId) == null) return
        val shouldAutoSelect = autoSelectBestAfterTest
        autoSelectBestAfterTest = false
        resetTestStatus()
        if (shouldAutoSelect) viewModelScope.launch(ioDispatcher) {
            val groupId = uiState.value.selectedGroupId
            if (groupId == PUBLIC_CURATED_SUBSCRIPTION_ID) {
                AngConfigManager.keepBestServers(groupId, 20)
                AngConfigManager.sortByTestResultsForSub(groupId)
                cacheMutex.withLock { groupDataCache.clear() }
                setupGroupTab(forceRefresh = true).join()
                loadGroup(groupId).firstOrNull()?.guid?.let(::updateSelectedGuid)
            }
        }
""")

replace_once(vm,
    """                    if (firstServer != null) {
                        val target = LocateTarget(selectedGroup, firstServer)
""",
    """                    if (firstServer != null) {
                        updateSelectedGuid(firstServer)
                        val target = LocateTarget(selectedGroup, firstServer)
""")

replace_once(menu,
    "    TestAllRealPing(R.string.title_real_ping_all_server),\n",
    "    TestAllRealPing(R.string.title_real_ping_all_server),\n    AutoSelectBest(R.string.auto_select_best),\n")

replace_once(screen,
    "                            MainMoreMenuAction.TestAllRealPing -> onAction(MainAction.TestRealAllServers)\n",
    "                            MainMoreMenuAction.TestAllRealPing -> onAction(MainAction.TestRealAllServers)\n                            MainMoreMenuAction.AutoSelectBest -> onAction(MainAction.AutoSelectBest)\n")

replace_once(tv_topbar,
    "        MainMoreMenuAction.TestAllRealPing -> onAction(MainAction.TestRealAllServers)\n",
    "        MainMoreMenuAction.TestAllRealPing -> onAction(MainAction.TestRealAllServers)\n        MainMoreMenuAction.AutoSelectBest -> onAction(MainAction.AutoSelectBest)\n")

replace_once(strings,
    '    <string name="get_public_config">Get Config</string>\n',
    '    <string name="get_public_config">Get Config</string>\n    <string name="auto_select_best">Auto Select Best</string>\n')

replace_once(screen,
    "import androidx.compose.foundation.layout.Box\n",
    "import androidx.compose.foundation.background\nimport androidx.compose.foundation.layout.Box\n")
replace_once(screen,
    "import androidx.compose.ui.layout.onSizeChanged\n",
    "import androidx.compose.ui.graphics.Brush\nimport androidx.compose.ui.graphics.Color\nimport androidx.compose.ui.layout.onSizeChanged\n")
replace_once(screen,
    """        Scaffold(
            contentWindowInsets = ScaffoldDefaults.contentWindowInsets,
""",
    """        Scaffold(
            modifier = Modifier.fillMaxSize().background(
                Brush.verticalGradient(listOf(Color(0xFF071426), Color(0xFF10243B), Color(0xFF17162F)))
            ),
            containerColor = Color.Transparent,
            contentWindowInsets = ScaffoldDefaults.contentWindowInsets,
""")

replace_once(bottom,
    "import androidx.compose.foundation.background\n",
    "import androidx.compose.foundation.background\nimport androidx.compose.foundation.border\n")
replace_once(bottom,
    """                        .clip(CircleShape)
                        .background(MaterialTheme.colorScheme.surfaceContainerHigh)
""",
    """                        .clip(CircleShape)
                        .background(Color(0xFFFFD54F))
                        """)

replace_once(bottom,
    """                            style = MaterialTheme.typography.bodyMedium.copy(
                                fontSize = fontSizeSp.sp,""",
    """                            style = MaterialTheme.typography.bodyMedium.copy(
                                color = Color(0xFF17202A),
                                fontSize = fontSizeSp.sp,""")

replace_once(theme,
    "    primary = Color(0xFFC0C0C0), // Silver Gray",
    "    primary = Color(0xFF45E4D0), // V2ray Sadi aqua")
replace_once(theme,
    "    secondary = Color(0xFFf97910), // Orange",
    "    secondary = Color(0xFF9A8CFF), // Soft violet")
replace_once(theme,
    "val colorPing = Color(0xFF009966) // Green",
    "val colorPing = Color(0xFF009966) // Green")
replace_once(theme,
    "val colorPingRed = Color(0xFFFF0099) // Pink Red",
    "val colorPingRed = Color(0xFFFF0099) // Red")
replace_once(theme,
    "    tertiary = Color(0xFF83D6B5), // Mint Green",
    "    tertiary = Color(0xFF60D5FF), // Ice blue")
replace_once(theme,
    "    background = Color(0xFF1C1B1F), // Near Black",
    "    background = Color(0xFF071426), // Deep navy")
replace_once(theme,
    "    surface = Color(0xFF1C1B1F), // Near Black",
    "    surface = Color(0xCC10243B), // Translucent navy glass")
replace_once(theme,
    "    surfaceContainerLowest = Color(0xFF0F0F12), // Near Black",
    "    surfaceContainerLowest = Color(0xFF081629), // Deep navy")
replace_once(theme,
    "    surfaceContainerLow = Color(0xFF1A191D), // Dark Gray",
    "    surfaceContainerLow = Color(0xFF0B1B30), // Navy glass")
replace_once(theme,
    "    surfaceContainer = Color(0xFF1E1D21), // Dark Gray",
    "    surfaceContainer = Color(0xFF10243B), // Navy glass")
replace_once(theme,
    "    surfaceContainerHigh = Color(0xFF282729), // Dark Gray",
    "    surfaceContainerHigh = Color(0xFF17304A), // Raised glass")
replace_once(theme,
    "    surfaceContainerHighest = Color(0xFF333234), // Dark Gray",
    "    surfaceContainerHighest = Color(0xFF203A55), // Highlight glass")
# Configure a persistent signing identity for repeatable APK updates.
gradle = Path("upstream/V2rayNG/app/build.gradle.kts")
replace_once(gradle,
    "    buildTypes {",
    """    signingConfigs {
        create("v2raySadi") {
            storeFile = file(System.getenv("ANDROID_KEYSTORE_PATH") ?: error("Missing ANDROID_KEYSTORE_PATH"))
            storePassword = System.getenv("ANDROID_KEYSTORE_PASSWORD") ?: error("Missing ANDROID_KEYSTORE_PASSWORD")
            keyAlias = System.getenv("ANDROID_KEY_ALIAS") ?: error("Missing ANDROID_KEY_ALIAS")
            keyPassword = System.getenv("ANDROID_KEY_PASSWORD") ?: error("Missing ANDROID_KEY_PASSWORD")
        }
    }

    buildTypes {
""")
replace_once(gradle,
    """    buildTypes {
        release {
""",
    """    buildTypes {
        debug {
            signingConfig = signingConfigs.getByName("v2raySadi")
        }
        release {
            signingConfig = signingConfigs.getByName("v2raySadi")
""")
replace_once(gradle, "        versionCode = 764", "        versionCode = 765")
print("Configured stable V2ray Sadi APK signing and incremented versionCode to 765.")

print("Applied V2ray Sadi glass dashboard and automatic best-server selection.")

print("Applied V2ray Sadi adaptive/legacy icon, Get Config subscription, and selected-profile deletion fix.")
