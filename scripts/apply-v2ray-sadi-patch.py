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
                    var totalConfigCount = 0\n                    var bestFeedCount = 0\n                    var bestFeedId = PUBLIC_CURATED_SUBSCRIPTION_ID\n                    var totalSuccessCount = 0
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
                        if (result.configCount > bestFeedCount)\n                            bestFeedCount = result.configCount\n                            bestFeedId = subscriptionId\n                    }

                    if (totalConfigCount > 0) {
                        setupGroupTab(forceRefresh = true).join()
                        subscriptionIdChanged(bestFeedId)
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
    'private const val PUBLIC_CURATED_SUBSCRIPTION_ID = "v2ray-sadi-vmess"\nprivate const val PUBLIC_FALLBACK_SUBSCRIPTION_ID = "v2ray-sadi-ss"\nprivate const val PUBLIC_CURATED_SUBSCRIPTION_URL = "https://radarhub.top/v2ray.txt"\nprivate const val PUBLIC_FALLBACK_SUBSCRIPTION_URL = "https://raw.githubusercontent.com/morpheusadam/v2ray-config/main/subs/bundles/best.txt"\n\nclass MainViewModel(\n')

replace_once(topbar,
    "import androidx.compose.material3.MaterialTheme\n",
    """import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Surface
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.sp
import androidx.compose.material3.Text
""")

replace_once(topbar,
    "    AppTopBar(\n",
    "    Column(modifier = Modifier.fillMaxWidth()) {\n        AppTopBar(\n")

replace_once(topbar,
    "    )\n}\n",
    """    )
        Row(
            modifier = Modifier
                .fillMaxWidth()
                .padding(horizontal = 14.dp, vertical = 5.dp),
            horizontalArrangement = Arrangement.spacedBy(12.dp)
        ) {
            SadiActionButton(
                modifier = Modifier.weight(1f).height(56.dp),
                title = stringResource(R.string.get_public_config),
                subtitle = "Refresh server list",
                emphasized = true,
                onClick = { onAction(MainAction.GetPublicConfig) }
            )
            SadiActionButton(
                modifier = Modifier.weight(1f).height(56.dp),
                title = stringResource(R.string.remove_failed_configs),
                subtitle = "Remove failed servers",
                emphasized = false,
                onClick = { onMoreMenuAction(MainMoreMenuAction.DeleteInvalid) }
            )
        }
    }
}

@Composable
private fun SadiActionButton(
    modifier: Modifier,
    title: String,
    subtitle: String,
    emphasized: Boolean,
    onClick: () -> Unit
) {
    val shape = RoundedCornerShape(17.dp)
    val gradient = if (emphasized) {
        listOf(Color(0xFFF2D99A), Color(0xFFC49A4A), Color(0xFF8E7138))
    } else {
        listOf(Color(0xFF41474B), Color(0xFF292D31), Color(0xFF202427))
    }
    Surface(
        modifier = modifier.clickable(onClick = onClick),
        shape = shape,
        color = Color.Transparent,
        border = BorderStroke(1.dp, if (emphasized) Color(0xFFFFE7AA) else Color(0x88D8B66A)),
        shadowElevation = if (emphasized) 10.dp else 6.dp
    ) {
        Box(
            modifier = Modifier
                .fillMaxSize()
                .background(Brush.verticalGradient(gradient)),
            contentAlignment = Alignment.Center
        ) {
            Column(horizontalAlignment = Alignment.CenterHorizontally) {
                Text(
                    text = title,
                    color = if (emphasized) Color(0xFF242321) else Color(0xFFF0D995),
                    fontSize = 14.sp,
                    fontWeight = FontWeight.Bold
                )
                Text(
                    text = subtitle,
                    color = if (emphasized) Color(0xFF51452C) else Color(0xFFCAC4B5),
                    fontSize = 10.sp
                )
            }
        }
    }
}
""")

replace_once(strings,
    '    <string name="app_name" translatable="false">v2rayNG</string>\n',
    '    <string name="app_name" translatable="false">V2ray Sadi</string>\n    <string name="get_public_config">Get Config</string>\n    <string name="remove_failed_configs">Clean Config</string>\n')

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

# Generate a luxury graphite-and-gold V2ray Sadi launcher icon.
from PIL import Image, ImageDraw, ImageFont
def make_icon(size, transparent=False):
    mode = "RGBA" if transparent else "RGB"
    image = Image.new(mode, (size,size), (0,0,0,0) if transparent else "#292D31")
    d = ImageDraw.Draw(image)
    sc=size/512
    p=lambda n:int(n*sc)
    gold="#D8B66A"; light="#F2D99A"; dark="#8E7138"
    d.ellipse((p(42),p(42),p(470),p(470)),outline=dark,width=max(1,p(3)))
    d.ellipse((p(52),p(52),p(460),p(460)),outline=gold,width=max(1,p(2)))
    d.arc((p(66),p(66),p(446),p(446)),205,335,fill=light,width=max(1,p(2)))
    try:
        big=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",p(78))
        small=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Oblique.ttf",p(31))
    except OSError:
        big=small=ImageFont.load_default()
    label="V2RAY"; bb=d.textbbox((0,0),label,font=big); w=bb[2]-bb[0]
    d.text(((size-w)/2,p(184)-bb[1]),label,font=big,fill=light)
    d.line((p(170),p(292),p(342),p(292)),fill=dark,width=max(1,p(2)))
    sig="sadi"; sb=d.textbbox((0,0),sig,font=small); sw=sb[2]-sb[0]
    d.text(((size-sw)/2,p(310)-sb[1]),sig,font=small,fill=gold)
    return image
icon_source=make_icon(512)
foreground=make_icon(432,True)
resource_root=root/"res"
(resource_root/"values").mkdir(parents=True,exist_ok=True)
(resource_root/"values/v2ray_sadi_colors.xml").write_text('<?xml version="1.0" encoding="utf-8"?>\n<resources><color name="v2ray_sadi_icon_background">#292D31</color></resources>\n')
adaptive='''<?xml version="1.0" encoding="utf-8"?>
<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">
<background android:drawable="@color/v2ray_sadi_icon_background" />
<foreground android:drawable="@mipmap/ic_launcher_foreground" />
<monochrome android:drawable="@mipmap/ic_launcher_foreground" />
</adaptive-icon>
'''
ad=resource_root/"mipmap-anydpi-v26"; ad.mkdir(parents=True,exist_ok=True)
(ad/"ic_launcher.xml").write_text(adaptive); (ad/"ic_launcher_round.xml").write_text(adaptive)
for density,pixels in {"mdpi":48,"hdpi":72,"xhdpi":96,"xxhdpi":144,"xxxhdpi":192}.items():
    rd=resource_root/f"mipmap-{density}"; rd.mkdir(parents=True,exist_ok=True)
    icon_source.resize((pixels,pixels),Image.Resampling.LANCZOS).save(rd/"ic_launcher.png",format="PNG",optimize=True)
    icon_source.resize((pixels,pixels),Image.Resampling.LANCZOS).save(rd/"ic_launcher_round.png",format="PNG",optimize=True)
    fg={"mdpi":108,"hdpi":162,"xhdpi":216,"xxhdpi":324,"xxxhdpi":432}[density]
    foreground.resize((fg,fg),Image.Resampling.LANCZOS).save(rd/"ic_launcher_foreground.png",format="PNG",optimize=True)
icon_source.save(root/"ic_launcher-web.png",format="PNG",optimize=True)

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
            if (groupId == PUBLIC_CURATED_SUBSCRIPTION_ID || groupId == PUBLIC_FALLBACK_SUBSCRIPTION_ID) {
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
                Brush.verticalGradient(listOf(Color(0xFF151719), Color(0xFF25292C), Color(0xFF17191B)))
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
# --- Premium graphite/gold glass UI and tactile raised tabs ---
tabbar=root/"java/com/v2ray/ang/ui/mobile/main/component/MainGroupTab.kt"
replace_once(tabbar,"import androidx.compose.foundation.BorderStroke\n","import androidx.compose.animation.core.animateFloatAsState\nimport androidx.compose.foundation.BorderStroke\n")
replace_once(tabbar,"import androidx.compose.foundation.background\n","import androidx.compose.foundation.background\nimport androidx.compose.foundation.border\n")
replace_once(tabbar,"import androidx.compose.ui.draw.clip\n","import androidx.compose.ui.draw.clip\nimport androidx.compose.ui.draw.shadow\n")
replace_once(tabbar,"import androidx.compose.ui.graphics.Color\n","import androidx.compose.ui.graphics.Brush\nimport androidx.compose.ui.graphics.Color\nimport androidx.compose.ui.graphics.graphicsLayer\n")
replace_once(tabbar,"private val TAB_BAR_PADDING = 3.dp","private val TAB_BAR_PADDING = 4.dp")
replace_once(tabbar,"private val TAB_SPACING = 2.dp","private val TAB_SPACING = 7.dp")
replace_once(tabbar,"private val TAB_HEIGHT = 30.dp","private val TAB_HEIGHT = 40.dp")
replace_once(tabbar,".padding(horizontal = 12.dp, vertical = 6.dp),",".padding(horizontal = 10.dp, vertical = 3.dp),")
replace_once(tabbar,"color = if (dark) colors.surfaceContainerHigh else colors.surface,\n        border = BorderStroke(0.5.dp, colors.outlineVariant.copy(alpha = if (dark) 0.6f else 0.35f)),\n        shadowElevation = 3.dp","color = if (dark) Color(0xCC303438) else colors.surface,\n        border = BorderStroke(0.8.dp, Color(0x66D8B66A)),\n        shadowElevation = 7.dp")
replace_once(tabbar,"    val colors = MaterialTheme.colorScheme\n    val bringIntoView","    val colors = MaterialTheme.colorScheme\n    val selectedScale by animateFloatAsState(if (selected) 1.035f else 1f, label = \"selected-tab-scale\")\n    val bringIntoView")
replace_once(tabbar,"            .clip(CircleShape)\n            .background(if (selected) colors.primary.copy(alpha = 0.12f) else Color.Transparent)\n            .selectable","            .graphicsLayer { scaleX = selectedScale; scaleY = selectedScale }\n            .shadow(if (selected) 8.dp else 0.dp, CircleShape)\n            .clip(CircleShape)\n            .background(if (selected) Brush.verticalGradient(listOf(Color(0xFFF0D995), Color(0xFFC49A4A))) else Brush.verticalGradient(listOf(Color.Transparent, Color.Transparent)))\n            .border(if (selected) 1.dp else 0.dp, if (selected) Color(0xFFFFE9B2) else Color.Transparent, CircleShape)\n            .selectable")
replace_once(tabbar,"color = if (selected) colors.primary else colors.onSurfaceVariant,","color = if (selected) Color(0xFF25282B) else colors.onSurfaceVariant,")
replace_once(tabbar,".background(if (selected) colors.primary else colors.onSurfaceVariant.copy(alpha = 0.55f))",".background(if (selected) Color(0xFF34302A) else colors.onSurfaceVariant.copy(alpha = 0.55f))")
replace_once(tabbar,"color = if (selected) colors.onPrimary else colors.surface,","color = if (selected) Color(0xFFFFE7AA) else colors.surface,")
replace_once(theme,"primary = Color(0xFF45E4D0), // V2ray Sadi aqua","primary = Color(0xFFD8B66A), // Champagne gold")
replace_once(theme,"secondary = Color(0xFF9A8CFF), // Soft violet","secondary = Color(0xFFAA8A4B), // Antique gold")
replace_once(theme,"tertiary = Color(0xFF60D5FF), // Ice blue","tertiary = Color(0xFFF0D995), // Pale gold")
replace_once(theme,"background = Color(0xFF071426), // Deep navy","background = Color(0xFF17191B), // Graphite")
replace_once(theme,
    'MmkvManager.decodeSettingsString(AppConfig.PREF_UI_MODE_NIGHT, "0")',
    'MmkvManager.decodeSettingsString(AppConfig.PREF_UI_MODE_NIGHT, "2")')
replace_once(theme,
    'MmkvManager.decodeSettingsBool(AppConfig.PREF_DYNAMIC_COLOR, true)',
    'MmkvManager.decodeSettingsBool(AppConfig.PREF_DYNAMIC_COLOR, false)')
replace_once(theme,"surface = Color(0xCC10243B), // Translucent navy glass","surface = Color(0xCC292D31), // Graphite glass")
replace_once(theme,"surfaceContainerLowest = Color(0xFF081629), // Deep navy","surfaceContainerLowest = Color(0xFF17191B), // Graphite")
replace_once(theme,"surfaceContainerLow = Color(0xFF0B1B30), // Navy glass","surfaceContainerLow = Color(0xCC222629), // Graphite glass")
replace_once(theme,"surfaceContainer = Color(0xFF10243B), // Navy glass","surfaceContainer = Color(0xCC292D31), // Graphite glass")
replace_once(theme,"surfaceContainerHigh = Color(0xFF17304A), // Raised glass","surfaceContainerHigh = Color(0xDD34393D), // Raised graphite glass")
replace_once(theme,"surfaceContainerHighest = Color(0xFF203A55), // Highlight glass","surfaceContainerHighest = Color(0xEE41474B), // Highlight graphite glass")
replace_once(theme,"secondary = Color(0xFFf97910), // Orange","secondary = Color(0xFFAA8A4B), // Antique gold")
replace_once(screen,"top = innerPadding.calculateTopPadding(),","top = (innerPadding.calculateTopPadding() - 7.dp).coerceAtLeast(0.dp),")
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
    "        release {",
    """        debug {
            signingConfig = signingConfigs.getByName("v2raySadi")
        }
        release {
            signingConfig = signingConfigs.getByName("v2raySadi")""")
replace_once(gradle, "        versionCode = 764", "        versionCode = 765")
print("Configured stable V2ray Sadi APK signing and incremented versionCode to 765.")

print("Applied V2ray Sadi glass dashboard and automatic best-server selection.")

print("Applied V2ray Sadi adaptive/legacy icon, Get Config subscription, and selected-profile deletion fix.")
