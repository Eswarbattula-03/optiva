"""Management command to seed OPTIVA TECHNOLOGIES with original catalog, users, orders & studio visuals."""
import io
import math
import random
from datetime import timedelta
from decimal import Decimal

from django.contrib.auth.models import User
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.utils import timezone
from PIL import Image, ImageDraw, ImageFilter

from apps.accounts.models import Address, CustomerProfile
from apps.analytics.models import SiteAnalytics
from apps.cart.models import Coupon
from apps.core.models import HeroBanner, SiteSetting, Testimonial
from apps.orders.models import Order, OrderItem
from apps.payments.models import Payment
from apps.products.models import Category, Product, ProductImage, Review


def _hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    h = hex_color.lstrip("#")
    return tuple(int(h[i : i + 2], 16) for i in (0, 2, 4))


def _render_studio_art(archetype: str, accent_hex: str = "#0a84ff", size=(1000, 750), variant: int = 0) -> ContentFile:
    """Render an original, futuristic studio-lit product visual using Pillow."""
    w, h = size
    ar, ag, ab = _hex_to_rgb(accent_hex)
    base = Image.new("RGB", size, (5, 7, 12))
    draw = ImageDraw.Draw(base)

    # Subtle radial studio glow
    glow = Image.new("RGBA", size, (0, 0, 0, 0))
    gdraw = ImageDraw.Draw(glow)
    cx, cy = w // 2 + (variant - 1) * 35, h // 2 - 20
    for r in range(380, 20, -18):
        alpha = int(max(0, (1 - r / 380.0) ** 2.2) * (58 if variant == 0 else 44))
        gdraw.ellipse((cx - r * 1.25, cy - r * 0.9, cx + r * 1.25, cy + r * 0.9), fill=(ar, ag, ab, alpha))
    # Subtle titanium rim light behind hardware
    gdraw.ellipse((cx - 290, cy - 190, cx + 290, cy + 190), outline=(210, 220, 235, 32), width=2)
    base = Image.alpha_composite(base.convert("RGBA"), glow.filter(ImageFilter.GaussianBlur(18)))

    layer = Image.new("RGBA", size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)

    # Floor horizon reflection ellipse
    d.ellipse((cx - 280, cy + 195, cx + 280, cy + 255), fill=(ar, ag, ab, 24))
    d.ellipse((cx - 210, cy + 208, cx + 210, cy + 242), fill=(255, 255, 255, 16))

    # Draw subtle concentric precision rings
    for idx in range(3):
        rr = 260 + idx * 42
        d.arc((cx - rr, cy - rr * 0.68, cx + rr, cy + rr * 0.68), start=195 + variant * 15, end=345 + variant * 15, fill=(255, 255, 255, 18 - idx * 4), width=1)

    if archetype == "headset":
        # Headband arc
        d.arc((cx - 245, cy - 190, cx + 245, cy + 140), start=180, end=360, fill=(140, 148, 162, 220), width=30)
        d.arc((cx - 238, cy - 183, cx + 238, cy + 133), start=190, end=350, fill=(225, 232, 245, 200), width=4)
        # Cushion arms
        d.rounded_rectangle((cx - 260, cy - 25, cx - 195, cy + 70), radius=24, fill=(45, 50, 62, 245), outline=(185, 195, 210, 130), width=2)
        d.rounded_rectangle((cx + 195, cy - 25, cx + 260, cy + 70), radius=24, fill=(45, 50, 62, 245), outline=(185, 195, 210, 130), width=2)
        # Titanium outer shell
        d.rounded_rectangle((cx - 220, cy - 92, cx + 220, cy + 112), radius=92, fill=(32, 36, 46, 255), outline=(220, 228, 240, 210), width=6)
        # Curved obsidian glass visor
        d.rounded_rectangle((cx - 202, cy - 76, cx + 202, cy + 96), radius=82, fill=(8, 11, 20, 255), outline=(ar, ag, ab, 170), width=3)
        # Dual internal micro-OLED optics glow
        for ox in (cx - 82, cx + 82):
            for rr in (56, 42, 26, 12):
                d.ellipse((ox - rr, cy + 10 - rr, ox + rr, cy + 10 + rr), outline=(ar, ag, ab, 200 - rr * 2), width=2)
            d.ellipse((ox - 16, cy - 6, ox + 16, cy + 26), fill=(ar, ag, ab, 150))
        # Glass specular sweep
        d.arc((cx - 190, cy - 72, cx + 190, cy + 88), start=198, end=275, fill=(255, 255, 255, 130), width=5)
        d.arc((cx - 175, cy - 58, cx + 175, cy + 74), start=205, end=248, fill=(255, 255, 255, 70), width=14)
        # Optical nose bridge cutout
        d.polygon([(cx - 32, cy + 112), (cx, cy + 68), (cx + 32, cy + 112)], fill=(5, 7, 12, 255))

    elif archetype == "glasses":
        # Temples
        d.line([(cx - 235, cy - 10), (cx - 140, cy - 110)], fill=(190, 198, 212, 220), width=10)
        d.line([(cx + 235, cy - 10), (cx + 140, cy - 110)], fill=(190, 198, 212, 220), width=10)
        # Left & right titanium rims
        for lx in (cx - 125, cx + 125):
            d.rounded_rectangle((lx - 110, cy - 56, lx + 110, cy + 78), radius=46, fill=(10, 16, 30, 225), outline=(218, 226, 238, 230), width=7)
            d.rounded_rectangle((lx - 96, cy - 42, lx + 96, cy + 64), radius=36, outline=(ar, ag, ab, 160), width=2)
            # Holographic HUD lines
            d.line([(lx - 58, cy + 12), (lx + 18, cy + 12)], fill=(ar, ag, ab, 140), width=2)
            d.line([(lx - 58, cy + 26), (lx + 42, cy + 26)], fill=(255, 255, 255, 90), width=2)
            d.arc((lx - 88, cy - 36, lx + 88, cy + 56), start=198, end=260, fill=(255, 255, 255, 115), width=4)
        # Bridge
        d.arc((cx - 32, cy - 34, cx + 32, cy + 18), start=180, end=360, fill=(225, 232, 245, 240), width=8)
        # Micro-camera indicator
        d.ellipse((cx - 224, cy - 14, cx - 210, cy), fill=(ar, ag, ab, 240))

    elif archetype == "audio":
        # Open titanium acoustic case glow
        d.rounded_rectangle((cx - 150, cy + 30, cx + 150, cy + 165), radius=52, fill=(24, 28, 38, 240), outline=(185, 195, 212, 190), width=4)
        d.ellipse((cx - 12, cy + 115, cx + 12, cy + 125), fill=(ar, ag, ab, 240))
        # Dual floating spatial pods
        for side, ox in ((-1, cx - 88), (1, cx + 88)):
            oy = cy - 48 + side * 8
            d.rounded_rectangle((ox - 16, oy + 20, ox + 16, oy + 125), radius=14, fill=(195, 204, 218, 245))
            d.ellipse((ox - 54, oy - 48, ox + 54, oy + 48), fill=(228, 234, 244, 255), outline=(ar, ag, ab, 170), width=3)
            d.ellipse((ox - 24, oy - 18, ox + 24, oy + 22), fill=(18, 22, 32, 255))
            d.ellipse((ox - 10, oy - 4, ox + 10, oy + 10), fill=(ar, ag, ab, 210))
        # Sound waves
        for rr in (150, 205, 260):
            d.arc((cx - rr, cy - rr * 0.65, cx + rr, cy + rr * 0.65), start=205, end=335, fill=(ar, ag, ab, int(120 - rr * 0.32)), width=2)

    elif archetype == "band":
        # Sleek angled titanium wearable band
        d.ellipse((cx - 190, cy - 120, cx + 190, cy + 120), outline=(168, 176, 192, 235), width=38)
        d.ellipse((cx - 190, cy - 120, cx + 190, cy + 120), outline=(240, 245, 255, 170), width=3)
        # Neural sensor core module
        d.rounded_rectangle((cx - 88, cy - 146, cx + 88, cy - 68), radius=26, fill=(12, 16, 28, 255), outline=(ar, ag, ab, 220), width=3)
        for ix in range(cx - 56, cx + 60, 18):
            bh = random.randint(10, 28)
            d.rounded_rectangle((ix, cy - 107 - bh // 2, ix + 8, cy - 107 + bh // 2), radius=4, fill=(ar, ag, ab, 220))

    elif archetype == "dock":
        # Cylindrical sculpted HoloDock base
        d.ellipse((cx - 195, cy + 55, cx + 195, cy + 145), fill=(26, 31, 42, 255), outline=(205, 214, 228, 220), width=4)
        d.rectangle((cx - 195, cy + 15, cx + 195, cy + 98), fill=(20, 24, 34, 255))
        d.ellipse((cx - 195, cy - 28, cx + 195, cy + 62), fill=(36, 42, 56, 255), outline=(220, 228, 240, 230), width=4)
        d.ellipse((cx - 145, cy - 8, cx + 145, cy + 44), outline=(ar, ag, ab, 230), width=4)
        # Volumetric projection cone
        d.polygon([(cx - 115, cy + 10), (cx - 185, cy - 175), (cx + 185, cy - 175), (cx + 115, cy + 10)], fill=(ar, ag, ab, 36))
        # Floating holo cube
        d.polygon([(cx, cy - 138), (cx + 72, cy - 96), (cx, cy - 54), (cx - 72, cy - 96)], fill=(ar, ag, ab, 95), outline=(255, 255, 255, 220), width=2)
        d.polygon([(cx - 72, cy - 96), (cx, cy - 54), (cx, cy + 20), (cx - 72, cy - 22)], fill=(ar, ag, ab, 55), outline=(255, 255, 255, 160), width=2)
        d.polygon([(cx + 72, cy - 96), (cx, cy - 54), (cx, cy + 20), (cx + 72, cy - 22)], fill=(ar, ag, ab, 75), outline=(255, 255, 255, 160), width=2)

    else:  # ring
        d.ellipse((cx - 150, cy - 150, cx + 150, cy + 150), outline=(170, 178, 194, 240), width=42)
        d.ellipse((cx - 150, cy - 150, cx + 150, cy + 150), outline=(245, 248, 255, 190), width=4)
        d.arc((cx - 130, cy - 130, cx + 130, cy + 130), start=220, end=320, fill=(ar, ag, ab, 240), width=7)
        # Inner core ring light
        d.ellipse((cx - 108, cy - 108, cx + 108, cy + 108), outline=(ar, ag, ab, 140), width=2)

    # Fine bokeh / starfield micro-accents
    rng = random.Random(hash((archetype, variant)))
    for _ in range(28):
        px = rng.randint(40, w - 40)
        py = rng.randint(30, h - 100)
        pr = rng.randint(1, 3)
        d.ellipse((px - pr, py - pr, px + pr, py + pr), fill=(255, 255, 255, rng.randint(25, 105)))

    composed = Image.alpha_composite(base, layer).convert("RGB")
    buf = io.BytesIO()
    composed.save(buf, format="PNG", optimize=True)
    return ContentFile(buf.getvalue(), name=f"optiva_{archetype}_{variant}.png")


class Command(BaseCommand):
    help = "Seed OPTIVA TECHNOLOGIES database with products, categories, studio visuals, coupons, and demo accounts."

    def handle(self, *args, **options):
        self.stdout.write("Seeding OPTIVA TECHNOLOGIES...")

        # 1. Site Settings
        SiteSetting.get_solo()

        # 2. Admin & Customer Accounts
        admin_user, created = User.objects.get_or_create(
            username="admin",
            defaults={
                "email": "admin@optiva.tech",
                "first_name": "OPTIVA",
                "last_name": "Administrator",
                "is_staff": True,
                "is_superuser": True,
            },
        )
        if created:
            admin_user.set_password("OptivaAdmin@2026")
            admin_user.save()
        CustomerProfile.objects.update_or_create(
            user=admin_user, defaults={"role": "admin", "email_verified": True, "phone": "+91 98000 00001"}
        )

        demo_user, created = User.objects.get_or_create(
            username="aarav",
            defaults={
                "email": "aarav@optiva.tech",
                "first_name": "Aarav",
                "last_name": "Mehta",
            },
        )
        if created:
            demo_user.set_password("OptivaUser@2026")
            demo_user.save()
        CustomerProfile.objects.update_or_create(
            user=demo_user, defaults={"role": "customer", "email_verified": True, "phone": "+91 98765 43210"}
        )
        Address.objects.get_or_create(
            user=demo_user,
            line1="402 Skyview Residences, Indiranagar",
            defaults={
                "full_name": "Aarav Mehta",
                "phone": "+91 98765 43210",
                "address_type": "home",
                "city": "Bengaluru",
                "state": "Karnataka",
                "postal_code": "560038",
                "country": "India",
                "is_default": True,
            },
        )

        # 3. Categories
        cat_specs = [
            ("Spatial Headsets", "spatial-headsets", "Dual 4K micro-OLED spatial computing.", "bi-badge-vr", "headset", "#0a84ff"),
            ("AR Smart Glasses", "ar-smart-glasses", "Featherlight optics for everyday intelligence.", "bi-eyeglasses", "glasses", "#38bdf8"),
            ("Spatial Audio", "spatial-audio", "Lossless 3D acoustic precision.", "bi-headphones", "audio", "#6366f1"),
            ("Neural Wearables", "neural-wearables", "Sub-millimeter biometric & gesture sensing.", "bi-activity", "band", "#0ea5e9"),
            ("Compute Docks", "compute-docks", "Volumetric hubs & desktop power.", "bi-cpu", "dock", "#2563eb"),
        ]
        categories = {}
        for idx, (name, slug, tagline, icon, arch, color) in enumerate(cat_specs):
            cat, c_created = Category.objects.get_or_create(
                slug=slug,
                defaults={
                    "name": name,
                    "tagline": tagline,
                    "description": f"Precision-engineered {name.lower()} designed in OPTIVA Labs.",
                    "icon_class": icon,
                    "display_order": idx,
                    "is_active": True,
                },
            )
            if not cat.image:
                cat.image.save(f"cat_{slug}.png", _render_studio_art(arch, color, size=(900, 650), variant=0), save=True)
            categories[slug] = cat

        # 4. Products
        product_specs = [
            {
                "category": "spatial-headsets",
                "name": "OPTIVA Vision One Pro",
                "sku": "OPV-V1P-2026",
                "tagline": "Infinite canvas. Zero compromise.",
                "short_description": "Flagship Grade-5 titanium spatial headset with dual 4K micro-OLED optics and Neural Core N2.",
                "description": "Engineered from a single block of aerospace titanium and curved optical glass, OPTIVA Vision One Pro transforms any room into a cinema-grade spatial workspace. Powered by our custom dual-chip Neural Core N2 and R1 optics co-processor, every gesture, gaze, and reflection renders at 120Hz with ultra-low 11ms photon latency.",
                "price": Decimal("249900.00"),
                "compare_at_price": Decimal("279900.00"),
                "stock": 18,
                "badge": "FLAGSHIP",
                "archetype": "headset",
                "primary_color": "#0a84ff",
                "weight": "430 g",
                "is_featured": True,
                "is_new_arrival": True,
                "sold_count": 48,
                "finishes": [
                    {"name": "Titanium Silver", "hex": "#c9ced6"},
                    {"name": "Obsidian Black", "hex": "#161920"},
                    {"name": "Quantum Blue", "hex": "#0a84ff"},
                ],
                "specs": {
                    "Display": "Dual 4K Micro-OLED (23M pixels)",
                    "Refresh Rate": "90Hz / 120Hz adaptive",
                    "Processor": "OPTIVA Neural Core N2 + R1 Optics",
                    "Field of View": "118° diagonal",
                    "Tracking": "12 cameras, 5 LiDAR sensors, IR eye tracking",
                    "Audio": "3D Ray-Traced Spatial Audio Pods",
                    "Battery": "Up to 3.5 hrs (external MagCell)",
                    "Connectivity": "Wi-Fi 7, Bluetooth 5.4, USB-C 40Gbps",
                },
                "highlights": [
                    "11ms photon-to-photon passthrough latency",
                    "Precision EyeSight front OLED glass",
                    "Seamless macOS / Windows / Android casting",
                    "Hand & voice spatial OS with zero controllers required",
                ],
            },
            {
                "category": "spatial-headsets",
                "name": "OPTIVA Vision Air",
                "sku": "OPV-VA-2026",
                "tagline": "Featherlight spatial power for everyone.",
                "short_description": "Compact magnesium-alloy spatial headset delivering dual 3.5K OLED clarity at just 290 grams.",
                "description": "OPTIVA Vision Air distills our spatial computing breakthroughs into a streamlined, all-day silhouette. Ideal for creators, engineers, and movie lovers seeking effortless comfort without sacrificing vibrant HDR color accuracy.",
                "price": Decimal("129900.00"),
                "compare_at_price": Decimal("149900.00"),
                "stock": 26,
                "badge": "NEW",
                "archetype": "headset",
                "primary_color": "#38bdf8",
                "weight": "290 g",
                "is_featured": True,
                "is_new_arrival": True,
                "sold_count": 64,
                "finishes": [
                    {"name": "Lunar Silver", "hex": "#d8dde6"},
                    {"name": "Graphite", "hex": "#2f3542"},
                ],
                "specs": {
                    "Display": "Dual 3.5K Micro-OLED",
                    "Refresh Rate": "90Hz",
                    "Processor": "OPTIVA N1 Spatial Chip",
                    "Field of View": "110° diagonal",
                    "Weight": "290 g",
                    "Battery": "Up to 4 hrs",
                },
                "highlights": ["Ultra-balanced ergonomic strap", "Instant spatial cinema mode", "Magnetic prescription lens inserts"],
            },
            {
                "category": "ar-smart-glasses",
                "name": "OPTIVA Lens Aero",
                "sku": "OPV-LA-2026",
                "tagline": "Intelligence, hidden in plain sight.",
                "short_description": "38-gram titanium AR smart glasses with dual waveguide HUD and live AI translation.",
                "description": "Designed for daily life, OPTIVA Lens Aero projects crisp translucent navigation, notifications, real-time speech translation, and private AI prompts directly onto custom sapphire waveguides.",
                "price": Decimal("54900.00"),
                "compare_at_price": Decimal("62900.00"),
                "stock": 35,
                "badge": "PRO",
                "archetype": "glasses",
                "primary_color": "#38bdf8",
                "weight": "38 g",
                "is_featured": True,
                "is_new_arrival": True,
                "sold_count": 92,
                "finishes": [
                    {"name": "Brushed Titanium", "hex": "#b7bec9"},
                    {"name": "Stealth Matte", "hex": "#1a1d24"},
                ],
                "specs": {
                    "Optics": "Dual Micro-LED Waveguide (1500 nits)",
                    "Camera": "12MP Ultra-Wide Privacy Shutter",
                    "Audio": "Directional Open-Ear Acoustic Beams",
                    "Battery": "14 hrs typical use + charging case",
                    "Water Resistance": "IPX4",
                },
                "highlights": ["Live 40-language subtitle translation", "On-device OPTIVA AI voice assistant", "Prescription-ready frames"],
            },
            {
                "category": "spatial-audio",
                "name": "OPTIVA Acoustic Pulse",
                "sku": "OPV-AP-2026",
                "tagline": "Hear every dimension of silence.",
                "short_description": "Planar-magnetic spatial audio pods with adaptive neural ANC and 24-bit lossless audio.",
                "description": "Acoustic Pulse pairs custom graphene planar drivers with real-time head tracking to anchor soundscapes precisely around you — whether inside a Vision One Pro session or commuting in a bustling city.",
                "price": Decimal("24900.00"),
                "compare_at_price": Decimal("29900.00"),
                "stock": 52,
                "badge": "NEW",
                "archetype": "audio",
                "primary_color": "#6366f1",
                "weight": "5.2 g (per pod)",
                "is_featured": True,
                "is_new_arrival": False,
                "sold_count": 135,
                "finishes": [
                    {"name": "Starlight Titanium", "hex": "#d4d8df"},
                    {"name": "Midnight", "hex": "#10131a"},
                ],
                "specs": {
                    "Drivers": "11mm Graphene Planar-Magnetic",
                    "Noise Cancellation": "Adaptive Neural ANC (up to 48 dB)",
                    "Codec": "24-bit / 96kHz Lossless Spatial",
                    "Battery": "9 hrs pods / 40 hrs with case",
                },
                "highlights": ["Dynamic head-tracked Dolby & spatial mixing", "Dual-beam crystal voice isolation", "Titanium wireless charging case"],
            },
            {
                "category": "neural-wearables",
                "name": "OPTIVA Neural Band S2",
                "sku": "OPV-NB2-2026",
                "tagline": "Control space with a whisper of motion.",
                "short_description": "EMG wrist controller and biometric wearable for effortless micro-gesture spatial control.",
                "description": "Detecting subtle neuromuscular signals before your fingers even finish moving, Neural Band S2 lets you pinch, scroll, zoom, and confirm commands in total privacy while continuously monitoring recovery, HRV, and focus metrics.",
                "price": Decimal("32900.00"),
                "compare_at_price": None,
                "stock": 29,
                "badge": "PRO",
                "archetype": "band",
                "primary_color": "#0ea5e9",
                "weight": "24 g",
                "is_featured": True,
                "is_new_arrival": True,
                "sold_count": 71,
                "finishes": [
                    {"name": "Titanium Mesh", "hex": "#c4cbd4"},
                    {"name": "Obsidian Fluoro", "hex": "#1d212b"},
                ],
                "specs": {
                    "Sensors": "16-channel sEMG, ECG, SpO2, Skin Temp",
                    "Latency": "< 4ms gesture trigger",
                    "Battery": "7 days standby",
                    "Rating": "5 ATM water resistant",
                },
                "highlights": ["Subtle desk-level micro-gestures", "Sleep, HRV & cognitive strain insights", "Syncs natively with Vision One & Lens Aero"],
            },
            {
                "category": "compute-docks",
                "name": "OPTIVA HoloDock X",
                "sku": "OPV-HDX-2026",
                "tagline": "Desk-scale volumetric computing.",
                "short_description": "Desktop neural workstation and volumetric light-field projector for designers & engineers.",
                "description": "HoloDock X supercharges every OPTIVA wearable over zero-latency Wi-Fi 7 while projecting interactive 3D previews above its anodized aluminum surface — built for CAD, architecture, and spatial cinema studios.",
                "price": Decimal("89900.00"),
                "compare_at_price": Decimal("99900.00"),
                "stock": 4,
                "badge": "LIMITED",
                "archetype": "dock",
                "primary_color": "#2563eb",
                "weight": "1.6 kg",
                "is_featured": True,
                "is_new_arrival": False,
                "sold_count": 23,
                "finishes": [
                    {"name": "Space Titanium", "hex": "#626a7a"},
                    {"name": "Matte Black", "hex": "#12151c"},
                ],
                "specs": {
                    "Compute": "OPTIVA N2 Ultra (48-core Neural Engine)",
                    "Memory": "64GB Unified High-Bandwidth",
                    "Ports": "3× Thunderbolt 5, HDMI 2.1, 10Gb Ethernet",
                    "Projection": "1080p Volumetric Tabletop Light-Field",
                },
                "highlights": ["Instant 120Hz wireless tether for Vision One", "Real-time 3D scene rendering", "Whisper-quiet vapor chamber cooling"],
            },
            {
                "category": "neural-wearables",
                "name": "OPTIVA Optic Ring",
                "sku": "OPV-OR-2026",
                "tagline": "Tactile precision on a single finger.",
                "short_description": "Grade-5 titanium smart ring with haptic scroll dial and encrypted biometric passkey.",
                "description": "Minimalist enough to forget you're wearing it, powerful enough to unlock your studio, adjust spatial volume, and track vitals around the clock.",
                "price": Decimal("18900.00"),
                "compare_at_price": Decimal("21900.00"),
                "stock": 40,
                "badge": "",
                "archetype": "ring",
                "primary_color": "#0a84ff",
                "weight": "3.1 g",
                "is_featured": False,
                "is_new_arrival": True,
                "sold_count": 58,
                "finishes": [
                    {"name": "Brushed Silver", "hex": "#cfd5de"},
                    {"name": "Stealth Black", "hex": "#14171f"},
                ],
                "specs": {
                    "Material": "PVD-coated Grade-5 Titanium",
                    "Battery": "6 days",
                    "Water Resistance": "100m (10 ATM)",
                    "Security": "FIDO2 Biometric Hardware Key",
                },
                "highlights": ["Micro-haptic gesture feedback", "Continuous sleep & readiness score", "Zero monthly subscription fees"],
            },
            {
                "category": "spatial-audio",
                "name": "OPTIVA Studio Headphones",
                "sku": "OPV-SH-2026",
                "tagline": "Master-grade acoustics without walls.",
                "short_description": "Over-ear anodized aluminum reference headphones with 60-hour spatial playback.",
                "description": "Crafted with memory-foam acoustic cups and dual neural DSPs, OPTIVA Studio Headphones deliver breathtaking instrument separation for film editing, spatial mixing, and lossless listening.",
                "price": Decimal("44900.00"),
                "compare_at_price": None,
                "stock": 3,
                "badge": "PRO",
                "archetype": "audio",
                "primary_color": "#0a84ff",
                "weight": "315 g",
                "is_featured": False,
                "is_new_arrival": False,
                "sold_count": 37,
                "finishes": [
                    {"name": "Titanium", "hex": "#b8c0cc"},
                    {"name": "Obsidian", "hex": "#171a22"},
                ],
                "specs": {
                    "Drivers": "50mm Beryllium Dynamic",
                    "Battery": "60 hrs ANC off / 42 hrs ANC on",
                    "Connectivity": "USB-C Lossless, 3.5mm, BT 5.4",
                },
                "highlights": ["Zero-latency studio wired mode", "Acoustic transparency with voice focus", "Magnetic replaceable cushions"],
            },
        ]

        created_products = []
        for spec in product_specs:
            prod, _ = Product.objects.get_or_create(
                sku=spec["sku"],
                defaults={
                    "category": categories[spec["category"]],
                    "name": spec["name"],
                    "tagline": spec["tagline"],
                    "short_description": spec["short_description"],
                    "description": spec["description"],
                    "price": spec["price"],
                    "compare_at_price": spec["compare_at_price"],
                    "stock": spec["stock"],
                    "badge": spec["badge"],
                    "archetype": spec["archetype"],
                    "primary_color": spec["primary_color"],
                    "available_finishes": spec["finishes"],
                    "specifications": spec["specs"],
                    "highlights": spec["highlights"],
                    "weight": spec["weight"],
                    "is_featured": spec["is_featured"],
                    "is_new_arrival": spec["is_new_arrival"],
                    "sold_count": spec["sold_count"],
                    "views_count": spec["sold_count"] * 18,
                },
            )
            if not prod.images.exists():
                for v in range(3):
                    img = ProductImage(
                        product=prod,
                        alt_text=f"{prod.name} studio angle {v + 1}",
                        caption=["Hero View", "Optical Detail", "Titanium Profile"][v],
                        is_primary=(v == 0),
                        display_order=v,
                    )
                    img.image.save(
                        f"{prod.slug}_{v}.png",
                        _render_studio_art(prod.archetype, prod.primary_color, variant=v),
                        save=True,
                    )
            created_products.append(prod)

        # 5. Reviews
        review_samples = [
            (5, "Pure sci-fi turned everyday tool", "The micro-OLED clarity on Vision One Pro is astonishing. Reading code on floating 4K monitors feels effortlessly sharp."),
            (5, "Worth every rupee", "Titanium fit, insane passthrough speed, and zero eye fatigue after 3-hour editing sessions."),
            (4, "Incredible optical engineering", "Setup took under 2 minutes and spatial audio anchors cleanly in the room. Highly recommended."),
        ]
        for idx, prod in enumerate(created_products[:4]):
            rating, title, comment = review_samples[idx % len(review_samples)]
            Review.objects.get_or_create(
                product=prod,
                user=demo_user,
                defaults={
                    "rating": rating,
                    "title": title,
                    "comment": comment,
                    "is_verified_purchase": True,
                    "is_approved": True,
                },
            )

        # 6. Coupons
        Coupon.objects.get_or_create(
            code="OPTIVA10",
            defaults={
                "description": "10% off orders above ₹10,000 (max ₹15,000 discount)",
                "discount_type": "percent",
                "discount_value": Decimal("10.00"),
                "min_order_amount": Decimal("10000.00"),
                "max_discount_amount": Decimal("15000.00"),
                "is_active": True,
            },
        )
        Coupon.objects.get_or_create(
            code="BEYOND5000",
            defaults={
                "description": "Flat ₹5,000 off orders above ₹50,000",
                "discount_type": "fixed",
                "discount_value": Decimal("5000.00"),
                "min_order_amount": Decimal("50000.00"),
                "is_active": True,
            },
        )

        # 7. Testimonials
        if not Testimonial.objects.exists():
            Testimonial.objects.bulk_create([
                Testimonial(
                    author_name="Rohan Kulkarni",
                    author_role="Principal Architect, Studio Forma Mumbai",
                    quote="Reviewing full-scale 3D structural models inside OPTIVA Vision One Pro shaved weeks off our client approval cycle.",
                    rating=5,
                    product_name="OPTIVA Vision One Pro",
                ),
                Testimonial(
                    author_name="Ananya Sharma",
                    author_role="Film Colorist, Prism Post Bengaluru",
                    quote="Color depth, micro-OLED contrast, and spatial audio accuracy put OPTIVA hardware in a league of its own.",
                    rating=5,
                    product_name="OPTIVA Vision Air",
                ),
                Testimonial(
                    author_name="Vikram Desai",
                    author_role="Founder, Quantum Robotics Hyderabad",
                    quote="I wear Lens Aero all day. Live translation and discreet AI lookups feel genuinely like magic.",
                    rating=5,
                    product_name="OPTIVA Lens Aero",
                ),
                Testimonial(
                    author_name="Meera Nair",
                    author_role="Spatial Audio Engineer, SonicLab Delhi",
                    quote="Acoustic Pulse delivers planar detail and spatial locking I previously only got in a treated studio.",
                    rating=5,
                    product_name="OPTIVA Acoustic Pulse",
                ),
            ])

        # 8. Hero Banner
        if not HeroBanner.objects.exists():
            banner = HeroBanner(
                title="Reality, Redefined.",
                eyebrow="OPTIVA TECHNOLOGIES — 2026 FLAGSHIP",
                subtitle="Meet Vision One Pro. Dual 4K micro-OLED optics housed inside sculpted Grade-5 titanium.",
                placement="home_hero",
                cta_text="Explore Vision One Pro",
                cta_url="/products/optiva-vision-one-pro/",
                secondary_cta_text="Launch 3D Lab",
                secondary_cta_url="/experience/",
                is_active=True,
                display_order=0,
            )
            banner.image.save("hero_vision_one.png", _render_studio_art("headset", "#0a84ff", size=(1400, 900), variant=0), save=True)

        # 9. Sample Orders & Payments for live dashboard charts
        if not Order.objects.exists():
            for days_ago, prod_idx, qty, status, method in [
                (140, 0, 1, "delivered", "razorpay"),
                (110, 2, 2, "delivered", "razorpay"),
                (82, 1, 1, "delivered", "cod"),
                (54, 3, 2, "delivered", "razorpay"),
                (26, 4, 1, "shipped", "razorpay"),
                (6, 5, 1, "confirmed", "razorpay"),
            ]:
                p = created_products[prod_idx]
                total = p.price * qty
                order = Order.objects.create(
                    user=demo_user,
                    email=demo_user.email,
                    full_name="Aarav Mehta",
                    phone="+91 98765 43210",
                    shipping_line1="402 Skyview Residences, Indiranagar",
                    shipping_city="Bengaluru",
                    shipping_state="Karnataka",
                    shipping_postal_code="560038",
                    shipping_country="India",
                    subtotal=total,
                    total_amount=total,
                    payment_method=method,
                    payment_status="paid" if method == "razorpay" else "cod",
                    status=status,
                    tracking_number=f"OPVTRK{100000 + days_ago}",
                    estimated_delivery=(timezone.now() + timedelta(days=4)).date(),
                )
                Order.objects.filter(pk=order.pk).update(created_at=timezone.now() - timedelta(days=days_ago))
                OrderItem.objects.create(
                    order=order,
                    product=p,
                    product_name=p.name,
                    product_sku=p.sku,
                    unit_price=p.price,
                    quantity=qty,
                    line_total=total,
                )
                Payment.objects.create(
                    order=order,
                    user=demo_user,
                    provider=method,
                    provider_order_id=f"order_seed_{order.order_number}" if method == "razorpay" else "",
                    provider_payment_id=f"pay_seed_{order.order_number}" if method == "razorpay" else "",
                    amount=total,
                    currency="INR",
                    status="captured" if method == "razorpay" else "cod_pending",
                )

        # 10. Seed sample analytics events if empty
        if not SiteAnalytics.objects.exists():
            events = []
            for path, ev, count in [
                ("/", "page_view", 18),
                ("/products/", "page_view", 14),
                ("/products/optiva-vision-one-pro/", "product_view", 12),
                ("/experience/", "page_view", 9),
                ("/cart/add/1/", "add_to_cart", 6),
                ("/api/assistant/chat/", "ai_query", 5),
            ]:
                for _ in range(count):
                    events.append(SiteAnalytics(event_type=ev, path=path, device_type=random.choice(["desktop", "desktop", "mobile", "tablet"])))
            SiteAnalytics.objects.bulk_create(events)

        self.stdout.write(self.style.SUCCESS("OPTIVA seed completed!"))
        self.stdout.write("  Admin Login   : admin / OptivaAdmin@2026")
        self.stdout.write("  Customer Login: aarav / OptivaUser@2026")
        self.stdout.write("  Active Coupons: OPTIVA10, BEYOND5000")
