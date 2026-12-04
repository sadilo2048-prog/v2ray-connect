from pathlib import Path

root = Path("upstream/V2rayNG/app/src/main")
vm = root / "java/com/v2ray/ang/vm/MainViewModel.kt"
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
                    val item = decodeSubscription(PUBLIC_SUBSCRIPTION_ID)
                        ?: SubscriptionItem()
                    item.remarks = "V2ray Sadi - Public Nodes"
                    item.url = PUBLIC_SUBSCRIPTION_URL
                    item.enabled = true
                    MmkvManager.encodeSubscription(PUBLIC_SUBSCRIPTION_ID, item)

                    val result = AngConfigManager.updateConfigViaSub(
                        SubscriptionCache(PUBLIC_SUBSCRIPTION_ID, item)
                    )
                    if (result.configCount > 0) {
                        setupGroupTab(forceRefresh = true).join()
                        subscriptionIdChanged(PUBLIC_SUBSCRIPTION_ID)
                        toast(getString(
                            R.string.title_update_subscription_result,
                            result.configCount,
                            result.successCount,
                            result.failureCount,
                            result.skipCount
                        ))
                    } else {
                        toastError(R.string.toast_failure)
                    }
                } catch (cancelled: CancellationException) {
                    throw cancelled
                } catch (error: Exception) {
                    LogUtil.e(AppConfig.TAG, "Failed to fetch public configs", error)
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
    'private const val PUBLIC_SUBSCRIPTION_ID = "v2ray-sadi-public"\nprivate const val PUBLIC_SUBSCRIPTION_URL = "https://radarhub.top/v2ray.txt"\n\nclass MainViewModel(\n')

replace_once(topbar,
    "import androidx.compose.material3.MaterialTheme\n",
    "import androidx.compose.material3.MaterialTheme\nimport androidx.compose.material3.Text\nimport androidx.compose.material3.TextButton\n")

replace_once(topbar,
    "            if (!showSearch) {\n                IconButton(onClick = { onSearchToggle(true) }) {\n",
    '''            if (!showSearch) {
                TextButton(onClick = { onAction(MainAction.GetPublicConfig) }) {
                    Text(stringResource(R.string.get_public_config))
                }
                IconButton(onClick = { onSearchToggle(true) }) {
''')

replace_once(strings,
    '    <string name="app_name" translatable="false">v2rayNG</string>\n',
    '    <string name="app_name" translatable="false">V2ray Sadi</string>\n    <string name="get_public_config">Get Config</string>\n')

# Draw the V2ray Sadi launcher icon directly during the build.
from PIL import Image, ImageDraw
icon_size = 512
icon_source = Image.new("RGB", (icon_size, icon_size), "#071A2E")
draw = ImageDraw.Draw(icon_source)
# Rounded deep-blue tile with a cyan orbital V mark.
draw.rounded_rectangle((18, 18, 494, 494), radius=112, fill="#0B2744", outline="#1BD5C8", width=10)
draw.ellipse((106, 106, 406, 406), outline="#1BD5C8", width=22)
draw.arc((130, 130, 382, 382), start=205, end=335, fill="#FFFFFF", width=20)
draw.line([(176, 176), (256, 350), (336, 176)], fill="#FFFFFF", width=34, joint="curve")
draw.ellipse((226, 226, 286, 286), fill="#1BD5C8")
for density, pixels in {"mdpi": 48, "hdpi": 72, "xhdpi": 96, "xxhdpi": 144, "xxxhdpi": 192}.items():
    resource_dir = root / f"res/mipmap-{density}"
    resource_dir.mkdir(parents=True, exist_ok=True)
    rendered = icon_source.resize((pixels, pixels), Image.Resampling.LANCZOS)
    for filename in ("ic_launcher.png", "ic_launcher_round.png"):
        rendered.save(resource_dir / filename, format="PNG", optimize=True)
icon_source.save(root / "ic_launcher-web.png", format="PNG", optimize=True)
print("Applied V2ray Sadi branding, public config button, and custom launcher icon.")
