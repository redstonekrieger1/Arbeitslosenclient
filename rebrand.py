import json, re, shutil, sys
from pathlib import Path
from PIL import Image, ImageDraw

R = Path(sys.argv[1])
NAME = "Arbeitslosenclient"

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
(R / "apps/app/tauri-release.conf.json").unlink()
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
    d.rounded_rectangle((40, 40, 984, 984), 200, fill=(24, 24, 32, 255))
    d.polygon([(512,170),(820,345),(512,520),(204,345)], fill=(255,184,77,255))
    d.polygon([(204,345),(512,520),(512,860),(204,685)], fill=(230,120,40,255))
    d.polygon([(820,345),(512,520),(512,860),(820,685)], fill=(180,80,30,255))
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
Image.new("RGB", Image.open(dmg).size, (24,24,32)).save(dmg)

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
