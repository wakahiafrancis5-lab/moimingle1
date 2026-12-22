import random
from io import BytesIO
from pathlib import Path
from django.conf import settings
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from accounts.models import User, Profile, ProfilePhoto, Swipe, notify

FEMALE = ["Wangari Mwende", "Zawadi Achieng", "Naomi Chepkemoi", "Faith Nyambura", "Joy Wafula", "Purity Kerubo", "Diana Jebet", "Stella Muthoni"]
MALE = ["Kevin Onyango", "Samuel Kiprono", "Victor Mwangi", "Collins Simiyu", "Alex Kariuki", "Ian Cheruiyot", "Moses Ouma", "Daniel Lagat"]
COURSES = ["Computer Engineering", "Information Technology", "Medicine and Surgery", "Law", "Nursing", "Commerce", "Education Arts", "Journalism", "Agribusiness", "Computer Science"]
BIOS = ["Coffee first, assignments later ☕", "Part-time bookworm, full-time foodie 🍜", "Looking for someone to share late-night library snacks with.",
        "Gym in the morning, Netflix at night. Let's be study partners 📚", "I laugh at my own jokes. You're welcome to join.",
        "Will trade my notes for good conversation 💬", "Sunsets, music and good vibes only ✨", "Moi life is better with the right company."]
DATES = ["Sunset walk and mandazi 🌅", "Library study date then chips", "Football match and roast maize", "Movie night with popcorn 🍿", "Picnic under the jacaranda trees"]
PALETTES = [((255, 77, 109), (255, 159, 67)), ((156, 39, 176), (255, 112, 67)), ((255, 112, 150), (255, 190, 120)),
            ((233, 30, 99), (126, 87, 194)), ((255, 138, 101), (255, 82, 82)), ((236, 64, 122), (255, 167, 38))]
CROPS = {  # (image, box) face crops from the two couple photos
    "female": [("couple1.jpg", (150, 290, 410, 637)), ("couple2.jpg", (215, 385, 455, 705))],
    "male": [("couple1.jpg", (395, 205, 655, 552)), ("couple2.jpg", (430, 300, 670, 620))],
}


def gradient_avatar(initial, pal):
    w, h = 720, 960
    img = Image.new("RGB", (w, h))
    px = img.load()
    (r1, g1, b1), (r2, g2, b2) = pal
    for y in range(h):
        t = y / h
        for x in range(w):
            s = (t * 0.7 + x / w * 0.3)
            px[x, y] = (int(r1 + (r2 - r1) * s), int(g1 + (g2 - g1) * s), int(b1 + (b2 - b1) * s))
    over = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(over)
    for _ in range(7):
        r = random.randint(60, 220); x = random.randint(-50, w); y = random.randint(-50, h)
        d.ellipse((x, y, x + r, y + r), fill=(255, 255, 255, random.randint(25, 60)))
    over = over.filter(ImageFilter.GaussianBlur(6))
    img = Image.alpha_composite(img.convert("RGBA"), over)
    d = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype("DejaVuSans-Bold.ttf", 360)
    except Exception:
        font = ImageFont.load_default()
    d.text((w / 2, h / 2), initial, fill=(255, 255, 255, 235), font=font, anchor="mm")
    return img.convert("RGB")


def to_file(img):
    buf = BytesIO(); img.save(buf, "JPEG", quality=85)
    return ContentFile(buf.getvalue(), name=f"demo_{random.randint(10**8, 10**9)}.jpg")


class Command(BaseCommand):
    help = "Create 16 fake DEMO/xxxx profiles for testing Discover (remove with remove_demo)"

    def handle(self, *args, **opts):
        random.seed(7)
        imgdir = Path(settings.BASE_DIR) / "static" / "img"
        made = 0
        crops_used = {"female": 0, "male": 0}
        people = [(n, "female") for n in FEMALE] + [(n, "male") for n in MALE]
        for i, (name, gender) in enumerate(people, 1):
            username = f"DEMO/{i:04d}/25"
            if User.objects.filter(username=username).exists():
                continue
            first, last = name.split(" ", 1)
            u = User.objects.create(username=username, first_name=first, last_name=last, course=random.choice(COURSES))
            u.set_unusable_password(); u.save()
            p = Profile.objects.get(user=u) if Profile.objects.filter(user=u).exists() else Profile(user=u)
            p.full_name = name; p.gender = gender; p.age = random.randint(19, 26)
            p.bio = random.choice(BIOS); p.ideal_date = random.choice(DATES)
            p.looking_for = random.choice([k for k, _ in Profile.LOOKING])
            p.interested_in = "male" if gender == "female" else "female"
            p.year_of_study = random.choice(["1", "2", "3", "4"])
            p.residence = random.choice(["hostel", "off", "town"])
            p.love_language = random.choice([k for k, _ in Profile.LOVE])
            p.interests = ",".join(random.sample(Profile.INTERESTS, random.randint(3, 6)))
            p.save()
            k = crops_used[gender]
            if k < len(CROPS[gender]) and (imgdir / CROPS[gender][k][0]).exists():
                fn, box = CROPS[gender][k]; crops_used[gender] += 1
                img = Image.open(imgdir / fn).convert("RGB").crop(box).resize((720, 960))
            elif i % 4 == 0:
                img = None
            else:
                img = gradient_avatar(first[0], random.choice(PALETTES))
            if img is not None:
                ProfilePhoto.objects.create(profile=p, image=to_file(img), is_primary=True)
            made += 1
        # first 6 demo users "like" every real user (every 3rd one super-likes) so you can test matches
        real = [u for u in User.objects.exclude(username__startswith="DEMO/") if hasattr(u, "profile") and u.profile.basics_complete]
        demos = list(User.objects.filter(username__startswith="DEMO/").order_by("username")[:6])
        liked = 0
        for r in real:
            for idx, d in enumerate(demos):
                kind = "super" if idx % 3 == 2 else "like"
                sw, new = Swipe.objects.get_or_create(from_user=d, to_user=r, defaults={"kind": kind})
                if new:
                    liked += 1
                    notify(r, d, "like", f"{d.first_name} {'super-liked' if kind == 'super' else 'liked'} you {'⭐' if kind == 'super' else '💘'}", "/likes/")
        self.stdout.write(self.style.SUCCESS(f"Created {made} demo profiles. {liked} demo likes sent to you - check the Likes page!"))
