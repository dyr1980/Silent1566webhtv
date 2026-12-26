#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
dyr1980/Silent1566webhtv 自定义补丁（幂等、全量原子写入）

作用：每次把原作者 Silent1566/webhtv 的全部文件覆盖过来之后，把下面三类改动自动恢复：
  1) 自动更新 / 项目主页地址 -> dyr1980/Silent1566webhtv（含 beta 的 CNB 兜底）
  2) 默认图标 -> 第二个（原版白底水晶立方体 ic_launcher_history），并清掉启动页/通知栏/快捷方式里的旧图残留
  3) 去掉启动画面：HomeActivity 主题 Theme.Splash -> Theme.App，点开图标直接进主界面

由 .github/workflows/dyr-custom-patch.yml 在 push 后自动执行；也可本地 `python3 .github/dyr-patch/apply.py`。
硬改动（更新地址、默认图标）任一锚点找不到 -> 整体不写并报错，转《方案二-手动修改清单.md》。
软改动（启动页/通知栏/快捷方式外观清理）找不到锚点只警告跳过，不阻塞核心补丁。
"""
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
OLD_REPO = "Silent1566/webhtv"
NEW_REPO = "dyr1980/Silent1566webhtv"
NEW_GH = "https://github.com/" + NEW_REPO

# ---------------------------------------------------------------- 常量内容
SPLASH_CUBE = '''<?xml version="1.0" encoding="utf-8"?>
<!-- dyr1980 自定义：启动页居中的原版水晶立方体（透明底，来自项目自带 ic_launcher_history） -->
<vector xmlns:android="http://schemas.android.com/apk/res/android"
    android:width="180dp"
    android:height="180dp"
    android:viewportWidth="512"
    android:viewportHeight="512">
    <path android:fillColor="#2DD4AA" android:pathData="M470.63,132.08l-32.68,73.34l-214.63,-126.83l32.68,-70.42z" />
    <path android:fillColor="#4CF5CB" android:pathData="M256,8.17l0,70.42l-32.68,-51.55z" />
    <path android:fillColor="#4CF5CB" android:pathData="M437.95,150.95l-181.95,170.41l-65.36,-137.73l65.36,-137.73z" />
    <path android:fillColor="#A3FBE5" android:pathData="M256,45.9l0,275.46l-214.63,-189.28l181.95,-105.05z" />
    <path android:fillColor="#68AEF4" android:pathData="M256,256l54.47,117.43l-54.47,130.4l-214.63,-123.92l69.68,-136.4z" />
    <path android:fillColor="#8FE1EA" android:pathData="M256,256l-214.63,123.91l0,-247.83z" />
    <path android:fillColor="#FFE08F" android:pathData="M470.63,379.91l-32.68,18.87l-41.4,-113.99z" />
    <path android:fillColor="#FFEAB2" android:pathData="M437.95,273.89l0,124.88l-181.95,105.05l0,-247.83z" />
    <path android:fillColor="#FFD159" android:pathData="M470.63,132.08l0,247.83l-32.68,-18.87l-21.79,-105.05l21.79,-105.05z" />
    <path android:fillColor="#FFE08F" android:pathData="M437.95,150.95l0,210.09l-181.95,-105.05z" />
    <path android:fillColor="#276AAD" android:pathData="M474.71,125.01L260.08,1.1c-2.53,-1.46 -5.64,-1.46 -8.17,0L37.29,125.01c-2.53,1.46 -4.09,4.16 -4.09,7.07v247.83c0,2.92 1.56,5.62 4.09,7.07l214.63,123.92c1.26,0.73 2.67,1.1 4.09,1.1s2.82,-0.37 4.09,-1.1L474.71,386.99c2.53,-1.46 4.09,-4.16 4.09,-7.07v-247.83C478.8,129.17 477.24,126.47 474.71,125.01z" />
</vector>
'''

STAT_CUBE = '''<?xml version="1.0" encoding="utf-8"?>
<!-- dyr1980 自定义：通知栏小图标（纯白立方体剪影，系统会自动着色） -->
<vector xmlns:android="http://schemas.android.com/apk/res/android"
    android:width="24dp"
    android:height="24dp"
    android:viewportWidth="512"
    android:viewportHeight="512">
    <path
        android:fillColor="#FFFFFF"
        android:pathData="M474.71,125.01L260.08,1.1c-2.53,-1.46 -5.64,-1.46 -8.17,0L37.29,125.01c-2.53,1.46 -4.09,4.16 -4.09,7.07v247.83c0,2.92 1.56,5.62 4.09,7.07l214.63,123.92c1.26,0.73 2.67,1.1 4.09,1.1s2.82,-0.37 4.09,-1.1L474.71,386.99c2.53,-1.46 4.09,-4.16 4.09,-7.07v-247.83C478.8,129.17 477.24,126.47 474.71,125.01z" />
</vector>
'''

MOBILE_SPLASH_BG = '''<?xml version="1.0" encoding="utf-8"?>
<!-- dyr1980 自定义：手机启动页 = 深蓝底 + 居中水晶立方体 -->
<layer-list xmlns:android="http://schemas.android.com/apk/res/android">
    <item>
        <shape android:shape="rectangle">
            <solid android:color="#09284E" />
        </shape>
    </item>
    <item
        android:drawable="@drawable/dyr_splash_cube"
        android:gravity="center" />
</layer-list>
'''

TV_SPLASH_BG = '''<?xml version="1.0" encoding="utf-8"?>
<!-- dyr1980 自定义：电视启动页 = 原背景色 + 居中大号水晶立方体 -->
<layer-list xmlns:android="http://schemas.android.com/apk/res/android">
    <item android:drawable="@color/startup_background" />
    <item
        android:width="360dp"
        android:height="360dp"
        android:drawable="@drawable/dyr_splash_cube"
        android:gravity="center" />
</layer-list>
'''

NEW_FILES = {
    "app/src/main/res/drawable/dyr_splash_cube.xml": SPLASH_CUBE,
    "app/src/main/res/drawable/dyr_stat_cube.xml": STAT_CUBE,
}

# 更新地址全局替换（硬改动）：原仓库 owner/repo -> 自己的 owner/repo
URL_FILES = [
    "app/src/main/java/com/fongmi/android/tv/utils/Github.java",
    "app/src/main/java/com/fongmi/android/tv/utils/GithubProxy.java",
    "app/src/mobile/java/com/fongmi/android/tv/ui/fragment/SettingEnhanceFragment.java",
    "app/src/leanback/java/com/fongmi/android/tv/ui/activity/SettingEnhanceActivity.java",
    "app/src/test/java/com/fongmi/android/tv/utils/GithubTest.java",
    "app/src/test/java/com/fongmi/android/tv/utils/GithubProxyTest.java",
]

# 启动页/通知栏/快捷方式（软改动）
MOBILE_SPLASH_XML = "app/src/mobile/res/drawable/mobile_startup_window_background.xml"
TV_SPLASH_XML = "app/src/main/res/drawable/startup_window_background.xml"
STAT_REF_FILES = [
    "app/src/main/java/com/fongmi/android/tv/node/NodeNotify.java",
    "app/src/main/java/com/fongmi/android/tv/node/NodeService.java",
    "app/src/main/java/com/fongmi/android/tv/node/OriginNodeService.java",
]
LAB_SERVICE = "app/src/main/java/com/fongmi/android/tv/lab/LabRuntimeService.java"
MOBILE_HOME = "app/src/mobile/java/com/fongmi/android/tv/ui/activity/HomeActivity.java"

HARD = []
SOFT = []


class HardError(Exception):
    pass


_orig = {}
_cur = {}

def _load(rel, soft=False):
    if rel in _cur:
        return _cur[rel]
    p = ROOT / rel
    if not p.is_file():
        if soft:
            return None
        raise HardError("缺少文件: " + rel + "（上游可能改了目录结构）")
    txt = p.read_text(encoding="utf-8")
    _orig[rel] = txt
    _cur[rel] = txt
    return txt

def _set(rel, txt):
    _cur[rel] = txt

def hard_sub(rel, old, new, what):
    s = _load(rel)
    if new in s:
        return False
    if old not in s:
        raise HardError(rel + ": 找不到锚点 [" + what + "]: " + old[:90])
    _set(rel, s.replace(old, new))
    HARD.append(rel + " <- " + what)
    return True

def hard_re(rel, pattern, repl, what, done=None):
    s = _load(rel)
    if done is not None and done(s):
        return False
    n, cnt = re.subn(pattern, repl, s, flags=re.S)
    if cnt == 0:
        raise HardError(rel + ": 正则未命中 [" + what + "]: " + pattern[:90])
    _set(rel, n)
    HARD.append(rel + " <- " + what)
    return True

def soft_sub(rel, old, new, what):
    s = _load(rel, soft=True)
    if s is None:
        SOFT.append("跳过(缺文件) " + rel + " [" + what + "]")
        return
    if new in s:
        return
    if old not in s:
        SOFT.append("跳过(锚点变了) " + rel + " [" + what + "]")
        return
    _set(rel, s.replace(old, new))
    HARD.append(rel + " <- " + what)

def soft_replace_all(rel, old, new, what):
    s = _load(rel, soft=True)
    if s is None:
        SOFT.append("跳过(缺文件) " + rel + " [" + what + "]")
        return
    if old not in s:
        if new not in s:
            SOFT.append("跳过(锚点变了) " + rel + " [" + what + "]")
        return
    _set(rel, s.replace(old, new))
    HARD.append(rel + " <- " + what)

def soft_overwrite(rel, content, what):
    p = ROOT / rel
    if not p.is_file():
        SOFT.append("跳过(缺文件) " + rel + " [" + what + "]")
        return
    s = _load(rel, soft=True)
    if s == content:
        return
    _set(rel, content)
    HARD.append(rel + " <- " + what)


def patch_urls():
    for rel in URL_FILES:
        s = _load(rel)
        if OLD_REPO in s:
            _set(rel, s.replace(OLD_REPO, NEW_REPO))
            HARD.append(rel + " <- 仓库地址 " + NEW_REPO)
        elif NEW_REPO not in s:
            raise HardError(rel + ": 找不到 " + OLD_REPO + " 也找不到 " + NEW_REPO)

    # Github.java: 去掉原作者 CNB 兜底镜像，改为自家 update-channel（硬）
    rel = "app/src/main/java/com/fongmi/android/tv/utils/Github.java"
    s = _load(rel)
    m = re.search(r'(private static final String CNB_MANIFEST\s*=\s*)("[^"]*"|GITHUB_UPDATE_CHANNEL)\s*;', s)
    if not m:
        raise HardError(rel + ": 找不到 CNB_MANIFEST 常量定义")
    if m.group(2) != "GITHUB_UPDATE_CHANNEL":
        _set(rel, s[:m.start(2)] + "GITHUB_UPDATE_CHANNEL" + s[m.end(2):])
        HARD.append(rel + " <- CNB_MANIFEST = GITHUB_UPDATE_CHANNEL")

    # GithubTest.java: CNB 断言同步改成自家 update-channel 地址（硬）
    rel = "app/src/test/java/com/fongmi/android/tv/utils/GithubTest.java"
    old_cnb = "https://cnb.cool/fish2035/webhtv-release/-/git/raw/main/apk/mobile-arm64_v8a-beta.json"
    new_cnb = NEW_GH + "/releases/download/update-channel/mobile-arm64_v8a-beta.json"
    s = _load(rel)
    if old_cnb in s:
        _set(rel, s.replace(old_cnb, new_cnb))
        HARD.append(rel + " <- GithubTest CNB 断言")
    elif "cnb.cool/fish2035" in s:
        raise HardError(rel + ": 仍有 fish2035 CNB 地址但格式不认识，需手动处理")


def patch_icon_default():
    # 默认图标模式 -> ICON_HISTORY（硬）
    rel = "app/src/main/java/com/fongmi/android/tv/setting/AppBranding.java"
    hard_sub(rel,
             "return normalizeIconMode(Prefers.getInt(ICON_KEY, ICON_CURRENT));",
             "return normalizeIconMode(Prefers.getInt(ICON_KEY, ICON_HISTORY));",
             "默认图标改为 ICON_HISTORY")

    # 手机 Manifest：交换两个 alias 的 enabled 默认值（硬）
    def flip_alias(rel, alias, want_enabled, what):
        s = _load(rel)
        m = re.search(r'<activity-alias\b[^>]*android:name="\.ui\.activity\.' + alias + r'"[^>]*>', s, re.S)
        if not m:
            raise HardError(rel + ": 找不到 " + alias + " 的 activity-alias")
        block = m.group(0)
        want = 'android:enabled="%s"' % ("true" if want_enabled else "false")
        other = 'android:enabled="%s"' % ("false" if want_enabled else "true")
        if want in block:
            return
        if other not in block:
            raise HardError(rel + ": " + alias + " 的 enabled 状态不是预期值")
        newblock = block.replace(other, want)
        _set(rel, s[:m.start()] + newblock + s[m.end():])
        HARD.append(rel + " <- " + what)

    flip_alias("app/src/mobile/AndroidManifest.xml", "HomeActivityCurrent", False, "Current alias 默认禁用")
    flip_alias("app/src/mobile/AndroidManifest.xml", "HomeActivityHistory", True, "History alias 默认启用")
    flip_alias("app/src/leanback/AndroidManifest.xml", "HomeActivityCurrent", False, "Current alias 默认禁用")
    flip_alias("app/src/leanback/AndroidManifest.xml", "HomeActivityHistory", True, "History alias 默认启用")

    # 电视 application 级横幅 -> 原版横幅（硬）
    rel = "app/src/leanback/AndroidManifest.xml"
    hard_re(rel, r'<application\b[^>]*android:banner="@mipmap/ic_banner"[^>]*>',
            '<application android:banner="@drawable/ic_banner_history">',
            "application 横幅改为原版",
            done=lambda s: bool(re.search(r'<application\b[^>]*android:banner="@drawable/ic_banner_history"', s, re.S)))

    # 主 Manifest application 级 icon / roundIcon -> 原版水晶立方体（硬）
    rel = "app/src/main/AndroidManifest.xml"
    s = _load(rel)
    m = re.search(r'<application\b[^>]*>', s, re.S)
    if not m:
        raise HardError(rel + ": 找不到 <application> 标签")
    block = m.group(0)
    newblock = block.replace('android:icon="@mipmap/ic_launcher"', 'android:icon="@drawable/ic_launcher_history"')
    newblock = newblock.replace('android:roundIcon="@mipmap/ic_launcher_round"', 'android:roundIcon="@drawable/ic_launcher_history"')
    if newblock != block:
        _set(rel, s[:m.start()] + newblock + s[m.end():])
        HARD.append(rel + " <- application icon/roundIcon 改为原版")
    elif '@drawable/ic_launcher_history' not in block:
        raise HardError(rel + ": <application> 里既不是 ic_launcher 也不是 ic_launcher_history")



def patch_no_splash():
    # 去掉启动画面：HomeActivity 由 Theme.Splash 改为 Theme.App，点图标直接进主界面（硬）
    for rel in ("app/src/mobile/AndroidManifest.xml", "app/src/leanback/AndroidManifest.xml"):
        s = _load(rel)
        m = re.search(r'<activity\b[^>]*android:name="\.ui\.activity\.HomeActivity"[^>]*>', s, re.S)
        if not m:
            raise HardError(rel + ": 找不到 HomeActivity 的 <activity> 声明")
        block = m.group(0)
        if 'android:theme="@style/Theme.Splash"' in block:
            newblock = block.replace('android:theme="@style/Theme.Splash"', 'android:theme="@style/Theme.App"')
            _set(rel, s[:m.start()] + newblock + s[m.end():])
            HARD.append(rel + " <- 去掉启动页 Theme.Splash -> Theme.App")
        elif 'android:theme="@style/Theme.App"' not in block:
            raise HardError(rel + ": HomeActivity 的 theme 既不是 Theme.Splash 也不是 Theme.App，需手动确认")


def patch_icon_cleanup():
    # 图标契约测试里的横幅计数（软：只是单测断言，不跑全量单测可忽略）
    rel = "app/src/test/java/com/fongmi/android/tv/setting/AppBrandingContractTest.java"
    s = _load(rel, soft=True)
    if s is not None:
        old = 'assertEquals(2, countOccurrences(manifest, "android:banner=\\"@mipmap/ic_banner\\""));'
        new = 'assertEquals(1, countOccurrences(manifest, "android:banner=\\"@mipmap/ic_banner\\""));'
        if new not in s and old in s:
            _set(rel, s.replace(old, new))
            HARD.append(rel + " <- 横幅计数断言 2->1")
        elif new not in s:
            SOFT.append("跳过(锚点变了) " + rel + " [横幅计数断言]")

    # 启动页（软）
    soft_overwrite(MOBILE_SPLASH_XML, MOBILE_SPLASH_BG, "手机启动页换水晶立方体")
    soft_overwrite(TV_SPLASH_XML, TV_SPLASH_BG, "电视启动页换水晶立方体")

    # 通知栏小图标（软）
    for rel in STAT_REF_FILES:
        soft_replace_all(rel, "R.drawable.ic_launcher_foreground", "R.drawable.dyr_stat_cube", "通知小图标换立方体")
    soft_replace_all(LAB_SERVICE, "R.mipmap.ic_launcher", "R.drawable.dyr_stat_cube", "通知小图标换立方体")

    # 桌面“直播”快捷方式图标（软）
    soft_sub(MOBILE_HOME,
             "IconCompat.createWithResource(this, R.mipmap.ic_launcher)",
             "IconCompat.createWithResource(this, R.drawable.ic_launcher_history)",
             "快捷方式图标换原版")


def main():
    try:
        patch_urls()
        patch_icon_default()
        patch_no_splash()
        patch_icon_cleanup()
    except HardError as e:
        print("::error title=自定义补丁失败::" + str(e))
        print("补丁失败，未写入任何文件：" + str(e))
        print("请改用《方案二-手动修改清单.md》，或按报错更新 .github/dyr-patch/apply.py")
        return 1

    written = []
    for rel, txt in _cur.items():
        if txt != _orig.get(rel):
            (ROOT / rel).write_text(txt, encoding="utf-8")
            written.append(rel)
    for rel, txt in NEW_FILES.items():
        p = ROOT / rel
        if not p.is_file() or p.read_text(encoding="utf-8") != txt:
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(txt, encoding="utf-8")
            written.append(rel)

    for w in SOFT:
        print("::warning title=自定义补丁提示::" + w)
    if not written:
        print("补丁已是最新，无需改动。")
        return 0
    print("已自动恢复 " + str(len(written)) + " 个文件：")
    for rel in written:
        print("  - " + rel)
    print("命中规则：")
    for h in HARD:
        print("  * " + h)
    return 0


if __name__ == "__main__":
    sys.exit(main())
