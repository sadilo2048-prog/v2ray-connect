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

print("Applied V2ray Sadi branding and one-tap public subscription integration.")
