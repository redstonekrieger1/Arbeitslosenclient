import json, os, re, shutil, sys
from pathlib import Path
from PIL import Image, ImageDraw

R = Path(sys.argv[1])
NAME = "Arbeitslosenclient"
REPO = os.environ["GITHUB_REPOSITORY"]
VERSION = os.environ["APP_VERSION"]
PUBKEY = "dW50cnVzdGVkIGNvbW1lbnQ6IG1pbmlzaWduIHB1YmxpYyBrZXk6IEMxMzhCRkQwQTY0RDM3RjUKUldUMU4wMm0wTDg0d1FaK1JoelRCbnFBMkQwV2dZTjVva2R6WldhbDJnR29NL2VZaVhGMTRLOXMK"

def sub(f, old, new, count=0, regex=False):
    p = R / f; s = p.read_text()
    if regex: s, n = re.subn(old, new, s, count=count, flags=re.S)
    else:
        n = s.count(old); s = s.replace(old, new)
    assert n, f"nicht gefunden in {f}: {old[:60]}"
    p.write_text(s)

# --- Tauri
for f in ["apps/app/tauri.conf.json", "apps/app/tauri.macos.conf.json", "apps/app/tauri.linux.conf.json"]:
    p = R / f; c = json.loads(p.read_text())
    if f.endswith("tauri.conf.json"):
        c.update(productName=NAME, mainBinaryName=NAME, identifier="Arbeitslosenclient")
        c["plugins"]["deep-link"]["desktop"]["schemes"] = ["arbeitslosenclient"]
    if "linux" in f: c["mainBinaryName"] = "Arbeitslosenclient"
    for w in c.get("app", {}).get("windows", []): w["title"] = NAME
    p.write_text(json.dumps(c, indent="\t") + "\n")
(R / "apps/app/tauri-release.conf.json").write_text(json.dumps({
    "bundle": {"createUpdaterArtifacts": True},
    "build": {"features": ["updater"]},
    "app": {"security": {"capabilities": ["ads", "core", "plugins", "updater"]}},
    "plugins": {"updater": {
        "pubkey": PUBKEY,
        "endpoints": [f"https://github.com/{REPO}/releases/latest/download/latest.json"],
        "windows": {"installMode": "quiet"}}}}, indent=2))
sub("apps/app/src/main.rs", "Loading Modrinth App!", f"Loading {NAME}!")
sub("apps/app/src/main.rs", "required to run Modrinth App.", f"required to run {NAME}.")
sub("packages/app-lib/src/lib.rs", "modrinth/theseus/", "arbeitslosenclient/")
sub("packages/app-lib/src/lib.rs", "support@modrinth.com", "private fork")

# --- Tracking aus
sub("packages/app-lib/src/api/analytics.rs",
    r"pub fn add_event\(source.*?\n}\n",
    "pub fn add_event(_source: &'static str, _event: AppEventType) {}\n", regex=True)
(R / "apps/app-frontend/src/helpers/error-reporting.ts").write_text(
    "import type { App } from 'vue'\nimport type { Router } from 'vue-router'\n\n"
    "export function setupErrorReporting(_app: App, _router: Router): void {}\n")
sub("apps/app-frontend/index.html", '\t\t<script src="https://tally.so/widgets/embed.js" async></script>\n', "")
sub("apps/app-frontend/index.html", "Modrinth App", NAME)

# --- Werbung aus
sub("apps/app-frontend/src/App.vue", r"const showAd = computed\(.*?\n\)\n", "const showAd = computed(() => false)\n", count=1, regex=True)
sub("apps/app-frontend/src/App.vue", r"const adConsentAvailable = computed\(.*?\)\n", "const adConsentAvailable = computed(() => false)\n", count=1, regex=True)
for fn, ret in [("init_ads_window", ""), ("update_ads_window_hold", ""), ("should_show_ads_consent_popup", " return false ")]:
    sub("apps/app-frontend/src/helpers/ads.js",
        rf"((?:export )?async function {fn}\([^)]*\) )\{{.*?\n\}}\n", rf"\1{{{ret}}}\n", count=1, regex=True)

# --- Logos
def icon(size):
    s = 1024; im = Image.new("RGBA", (s, s), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((40, 40, 984, 984), 200, fill=(10, 8, 8, 255))
    d.polygon([(512,170),(820,345),(512,520),(204,345)], fill=(255,70,70,255))
    d.polygon([(204,345),(512,520),(512,860),(204,685)], fill=(215,25,35,255))
    d.polygon([(820,345),(512,520),(512,860),(820,685)], fill=(140,10,20,255))
    return im.resize((size, size), Image.LANCZOS)

icons = R / "apps/app/icons"
for p in icons.glob("*.png"): icon(Image.open(p).width).save(p)
for n in ["icon.ico", "favicon.ico"]:
    icon(256).save(icons / n, sizes=[(x, x) for x in (16, 32, 48, 64, 128, 256)])
icon(1024).save(icons / "icon.icns")
shutil.rmtree(icons / "apple.icon")

mark = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2" stroke-linejoin="round"><path d="M12 2 21 7v10l-9 5-9-5V7z"/><path d="M3 7l9 5 9-5M12 12v10"/></svg>\n')
B = R / "packages/assets/branding"
for p in B.rglob("*.svg"): p.write_text(mark)
for p in B.rglob("*.webp"): Image.new("RGBA", Image.open(p).size, (0,0,0,0)).save(p)
dmg = R / "apps/app/dmg/dmg-background.png"
Image.new("RGB", Image.open(dmg).size, (10,8,8)).save(dmg)

text = ('<template>\n\t<span class="inline-flex items-center text-xl font-extrabold whitespace-nowrap">'
        f'{NAME}</span>\n</template>\n')
for n in ["TextLogo.vue", "AnimatedLogo.vue"]:
    (R / "packages/ui/src/components/brand" / n).write_text(text)
sub("apps/app-frontend/src/components/ui/SplashScreen.vue", r"<svg\s.*?</svg>",
    f'<h1 class="text-4xl font-extrabold text-contrast">{NAME}</h1>', count=1, regex=True)
shutil.rmtree(R / ".github/assets", ignore_errors=True)
(R / ".idea/icon.svg").unlink(missing_ok=True)

# --- sichtbare Texte
for p in (R / "apps/app-frontend/src/locales").rglob("*.json"):
    p.write_text(p.read_text().replace("Modrinth App", NAME))

# --- Web- und Server-Teile raus
for d in ["apps/frontend", "apps/labrinth", "apps/docs", "apps/meta-generator"]:
    shutil.rmtree(R / d)
for m in ["apps/labrinth", "apps/meta-generator"]:
    sub("Cargo.toml", f'  "{m}",\n', "")

# --- Version (muss für Updates steigen)
sub("apps/app-frontend/package.json", r'"version": "[^"]*"', f'"version": "{VERSION}"', count=1, regex=True)
for f in ["apps/app/Cargo.toml", "packages/app-lib/Cargo.toml"]:
    sub(f, r'\nversion = "[^"]*"', f'\nversion = "{VERSION}"', count=1, regex=True)

# --- Rot/Schwarz
red = {
    "surface-1": "#080606", "surface-1-5": "#0b0808", "surface-2": "#100b0b", "surface-2-5": "#150e0e",
    "surface-3": "#1a1111", "surface-4": "#261718", "surface-5": "#43242a",
    "color-brand": "#ff2e3f", "color-brand-highlight": "rgba(255, 46, 63, 0.25)",
    "color-brand-shadow": "rgba(255, 46, 63, 0.7)", "color-brand-stroke": "#8f0f1b",
    "color-text-primary": "#ffffff", "color-text-default": "#d9c9c9", "color-text-tertiary": "#a98f90",
    "color-accent-contrast": "#ffffff",
    "loading-bar-gradient": "linear-gradient(to right, #ff2e3f 0%, #8f0f1b 100%)",
    "brand-gradient-bg": "linear-gradient(0deg, #1a0709 0%, #0b0808 100%)",
    "brand-gradient-button": "#261718", "brand-gradient-border": "#43242a",
}
css = (R / "packages/assets/styles/variables.css")
css.write_text(css.read_text() + "\n:root, .dark-mode, .light-mode, .oled-mode, .retro-mode {\n"
    + "".join(f"\t--{k}: {v} !important;\n" for k, v in red.items()) + "}\n")

# --- altes Logo und Begrüßung
icon(256).save(R / "apps/app-frontend/src/assets/welcome/modrinth-social-icon.png")
(R / "apps/app-frontend/src/assets/modrinth_app.svg").write_text(mark)
sub("apps/app-frontend/src/features/library/pages/library-page/components/WelcomeScreen.vue",
    "Welcome to Modrinth", f"Welcome to {NAME}")
for p in (R / "apps/app-frontend/src/locales").rglob("*.json"):
    d = json.loads(p.read_text())
    m = d.get("app.welcome-screen.title")
    if m:
        m["message"] = m["message"].replace("Modrinth", NAME)
        p.write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n")

# --- Modrinth-Konto, Hosting, Freunde, News raus
app = "apps/app-frontend/src/App.vue"
sub(app, r'\t\t\t<NavButton\n\t\t\t\tv-tooltip\.right="formatMessage\(messages\.modrinthHosting\)".*?</NavButton>\n', "", count=1, regex=True)
sub(app, r'(\t\t\t<IconButton\n\t\t\t\tv-if="credentials === undefined".*?)(\n\t\t</div>\n\t\t<AppTitleBar)',
    r'\t\t\t<template v-if="false">\n\1\n\t\t\t</template>\2', count=1, regex=True)
sub(app, r'\tfetch\(`https://api\.modrinth\.com/appCriticalAnnouncement.*?console\.log\(.*?\n\t\t}\)\n', "", count=1, regex=True)
sub(app, "https://modrinth.com/news/changelog?filter=app", f"https://github.com/{REPO}/releases")
side = "apps/app-frontend/src/app/shell/sidebar/index.vue"
sub(side, 'v-show="showFriendsList"', 'v-if="false"')
sub(side, r'\t\t\t\t\t<PrideFundraiserBanner\n.*?<NewsSidebar [^\n]*/>\n', "", count=1, regex=True)
check = "apps/app-frontend/src/features/onboarding/checklist.vue"
sub(check, r"\t{\n\t\tid: 'login-modrinth',.*?\n\t},\n", "", count=1, regex=True)
sub(check, 'v-if="isReady && showChecklist"',
    'v-if="isReady && showChecklist && !(hasCreatedInstance && hasLoggedIntoMinecraft)"')
sub("apps/app/src/api/auth.rs", "Sign into Modrinth", "Bei Microsoft anmelden")
