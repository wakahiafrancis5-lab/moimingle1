import re
from django.contrib.auth.models import AbstractUser
from django.db import models


def normalize_adm(value: str) -> str:
    """CPE/3671/25 style: uppercase, no spaces, forward slashes."""
    return re.sub(r"\s+", "", (value or "")).replace("\\", "/").upper()


class User(AbstractUser):
    """username == admission number (e.g. CPE/3671/25)."""
    course = models.CharField(max_length=120, blank=True)
    is_verified = models.BooleanField(default=False, help_text="Verified by an admin (badge)")
    ban_reason = models.CharField(max_length=200, blank=True)

    @property
    def admission_number(self):
        return self.username

    @property
    def display_name(self):
        return self.first_name or self.username


class AdmissionRecord(models.Model):
    """The list of real Moi University admission numbers (uploaded by admin)."""
    admission_number = models.CharField(max_length=30, unique=True)
    full_name = models.CharField(max_length=150, blank=True)
    course = models.CharField(max_length=120, blank=True)
    is_admin = models.BooleanField(default=False, help_text="Becomes site admin on registration")
    registered = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["admission_number"]

    def save(self, *a, **kw):
        self.admission_number = normalize_adm(self.admission_number)
        super().save(*a, **kw)

    def __str__(self):
        return self.admission_number


class Profile(models.Model):
    GENDER = [("male", "Male"), ("female", "Female"), ("other", "Non-binary / Other")]
    INTERESTED = [("male", "Men"), ("female", "Women"), ("everyone", "Everyone")]
    LOOKING = [("relationship", "💍 A relationship"), ("casual", "🔥 Something casual"),
               ("friends", "🤝 New friends"), ("study", "📚 A study buddy"), ("unsure", "🤔 Still figuring it out")]
    YEAR = [("1", "Year 1"), ("2", "Year 2"), ("3", "Year 3"), ("4", "Year 4"), ("5", "Year 5"), ("6", "Year 6"), ("pg", "Postgraduate")]
    RESIDENCE = [("hostel", "On campus (hostel)"), ("off", "Off campus"), ("town", "Eldoret town"), ("hidden", "Prefer not to say")]
    LOVE = [("words", "Words of affirmation"), ("time", "Quality time"), ("gifts", "Gifts"), ("acts", "Acts of service"), ("touch", "Physical touch")]
    INTERESTS = ["Football", "Music", "Gaming", "Reading", "Movies", "Travel", "Hiking", "Cooking", "Gym", "Dancing",
                 "Photography", "Coding", "Art", "Poetry", "Faith", "Volunteering", "Business", "Debating", "Fashion",
                 "Anime", "Chess", "Swimming", "Karaoke", "Study dates", "Netflix", "Foodie", "Memes", "Running"]
    MAX_INTERESTS = 8

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profile")
    full_name = models.CharField(max_length=100, blank=True)
    gender = models.CharField(max_length=10, choices=GENDER, blank=True)
    age = models.PositiveSmallIntegerField(null=True, blank=True)
    bio = models.CharField(max_length=400, blank=True)
    looking_for = models.CharField(max_length=20, choices=LOOKING, blank=True)
    interested_in = models.CharField(max_length=10, choices=INTERESTED, blank=True)
    year_of_study = models.CharField(max_length=3, choices=YEAR, blank=True)
    residence = models.CharField(max_length=10, choices=RESIDENCE, blank=True)
    hometown = models.CharField(max_length=80, blank=True)
    ideal_date = models.CharField(max_length=160, blank=True)
    love_language = models.CharField(max_length=10, choices=LOVE, blank=True)
    interests = models.TextField(blank=True, help_text="comma separated")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    last_seen = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"Profile<{self.user.username}>"

    @property
    def basics_complete(self):
        return bool(self.full_name and self.gender and self.age)

    @property
    def interest_list(self):
        return [i for i in self.interests.split(",") if i]

    @property
    def first_name(self):
        return (self.full_name or self.user.username).split(" ")[0]

    @property
    def initial(self):
        return (self.full_name or self.user.username)[:1].upper()

    @property
    def primary_photo(self):
        return self.photos.filter(is_primary=True).first() or self.photos.first()

    @property
    def completeness(self):
        n = self.photos.count()
        score = 0
        score += 10 if self.full_name else 0
        score += 10 if self.gender else 0
        score += 10 if self.age else 0
        score += 25 if n >= 1 else 0
        score += 5 if n >= 3 else 0
        score += 10 if self.bio else 0
        score += 5 if self.user.course else 0
        score += 5 if self.looking_for else 0
        score += 5 if self.interested_in else 0
        score += 10 if len(self.interest_list) >= 3 else 0
        score += 5 if self.ideal_date else 0
        return score

    def todo(self):
        """Missing items, most valuable first: (label, url_name)."""
        n = self.photos.count()
        t = []
        if n == 0: t.append(("Add a profile photo — profiles with photos get way more attention", "profile_photos"))
        if not self.bio: t.append(("Write a short bio", "profile_edit"))
        if len(self.interest_list) < 3: t.append(("Pick at least 3 interests", "profile_edit"))
        if not self.looking_for: t.append(("Say who you're looking for", "profile_edit"))
        if not self.interested_in: t.append(("Tell us who you're interested in", "profile_edit"))
        if not self.user.course: t.append(("Add your course", "profile_edit"))
        if not self.ideal_date: t.append(("Describe your ideal campus date", "profile_edit"))
        if 0 < n < 3: t.append(("Add more photos (3 or more is best)", "profile_photos"))
        return t


class ProfilePhoto(models.Model):
    MAX = 6
    profile = models.ForeignKey(Profile, on_delete=models.CASCADE, related_name="photos")
    image = models.ImageField(upload_to="photos/%Y/%m")
    is_primary = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-is_primary", "created_at"]


def get_profile(user):
    return Profile.objects.get_or_create(user=user)[0]


class ProfileView(models.Model):
    viewer = models.ForeignKey(User, on_delete=models.CASCADE, related_name="views_made")
    viewed = models.ForeignKey(User, on_delete=models.CASCADE, related_name="views_received")
    count = models.PositiveIntegerField(default=1)
    last_viewed = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ("viewer", "viewed")
        ordering = ["-last_viewed"]


class Notification(models.Model):
    KINDS = [("view", "Profile view"), ("like", "Like"), ("match", "Match"), ("message", "Message"), ("system", "System")]
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="notifications")
    actor = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    kind = models.CharField(max_length=10, choices=KINDS)
    text = models.CharField(max_length=200)
    url = models.CharField(max_length=200, blank=True)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]


def notify(user, actor, kind, text, url=""):
    """Single entry point for notifications: saves it AND pushes it live over the WebSocket."""
    n = Notification.objects.create(user=user, actor=actor, kind=kind, text=text, url=url)
    try:
        from . import chat
        photo, initial, name = "", "♥", ""
        if actor is not None:
            ap = get_profile(actor)
            ph = ap.primary_photo
            photo, initial, name = (ph.image.url if ph else ""), ap.initial, ap.first_name
        chat.push(user.id, {"type": "notification", "id": n.id, "kind": kind, "text": text, "url": url,
                            "name": name, "photo": photo, "initial": initial, "time": "just now",
                            "count": Notification.objects.filter(user=user, is_read=False).count()})
    except Exception:
        pass
    return n


class Swipe(models.Model):
    KINDS = [("like", "Like"), ("super", "Super like"), ("pass", "Pass")]
    from_user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="swipes_made")
    to_user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="swipes_received")
    kind = models.CharField(max_length=5, choices=KINDS)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ("from_user", "to_user")


class Match(models.Model):
    """user_a.id < user_b.id always."""
    user_a = models.ForeignKey(User, on_delete=models.CASCADE, related_name="+")
    user_b = models.ForeignKey(User, on_delete=models.CASCADE, related_name="+")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("user_a", "user_b")
        ordering = ["-created_at"]

    def other(self, user):
        return self.user_b if self.user_a_id == user.id else self.user_a


class Message(models.Model):
    match = models.ForeignKey(Match, on_delete=models.CASCADE, related_name="messages")
    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name="+")
    body = models.TextField(max_length=2000)
    created_at = models.DateTimeField(auto_now_add=True)
    read_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["id"]
        indexes = [models.Index(fields=["match", "id"])]


class Block(models.Model):
    blocker = models.ForeignKey(User, on_delete=models.CASCADE, related_name="blocks_made")
    blocked = models.ForeignKey(User, on_delete=models.CASCADE, related_name="blocks_received")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("blocker", "blocked")


class Report(models.Model):
    REASONS = [("fake", "Fake profile or catfishing"), ("harass", "Harassment or abusive messages"),
               ("photos", "Inappropriate photos"), ("scam", "Spam or scam"), ("underage", "Seems under 18"),
               ("other", "Something else")]
    STATUS = [("open", "Open"), ("resolved", "Resolved"), ("dismissed", "Dismissed")]
    reporter = models.ForeignKey(User, on_delete=models.CASCADE, related_name="reports_made")
    reported = models.ForeignKey(User, on_delete=models.CASCADE, related_name="reports_against")
    reason = models.CharField(max_length=10, choices=REASONS)
    details = models.CharField(max_length=500, blank=True)
    status = models.CharField(max_length=10, choices=STATUS, default="open")
    admin_note = models.CharField(max_length=300, blank=True)
    handled_by = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    created_at = models.DateTimeField(auto_now_add=True)
    handled_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
