from django import forms
from .models import Profile

BASICS = ["full_name", "gender", "age"]
ABOUT = ["course", "year_of_study", "looking_for", "interested_in", "bio", "interests",
         "residence", "hometown", "ideal_date", "love_language"]


def _sel(choices, label):
    return forms.ChoiceField(choices=[("", label)] + list(choices), required=False)


class ProfileForm(forms.ModelForm):
    full_name = forms.CharField(max_length=100, label="Your name",
        widget=forms.TextInput(attrs={"placeholder": "e.g. Amina Wanjiru"}))
    gender = forms.ChoiceField(choices=Profile.GENDER, label="I am", widget=forms.RadioSelect)
    age = forms.IntegerField(min_value=18, max_value=60, label="Age",
        error_messages={"min_value": "You must be 18 or older to use MoiMingle."},
        widget=forms.NumberInput(attrs={"placeholder": "18+"}))
    course = forms.CharField(max_length=120, required=False, label="Course",
        widget=forms.TextInput(attrs={"placeholder": "e.g. Computer Engineering"}))
    year_of_study = _sel(Profile.YEAR, "Select year")
    looking_for = forms.ChoiceField(choices=Profile.LOOKING, required=False, label="I'm looking for", widget=forms.RadioSelect)
    interested_in = forms.ChoiceField(choices=Profile.INTERESTED, required=False, label="Interested in", widget=forms.RadioSelect)
    bio = forms.CharField(max_length=400, required=False, label="About me",
        widget=forms.Textarea(attrs={"rows": 4, "placeholder": "A few lines about you — what makes you smile, what you're studying, your vibe…", "maxlength": 400}))
    interests = forms.MultipleChoiceField(choices=[(i, i) for i in Profile.INTERESTS], required=False,
        widget=forms.CheckboxSelectMultiple, label="Interests")
    residence = _sel(Profile.RESIDENCE, "Where do you stay?")
    hometown = forms.CharField(max_length=80, required=False, label="Hometown / county",
        widget=forms.TextInput(attrs={"placeholder": "e.g. Nandi"}))
    ideal_date = forms.CharField(max_length=160, required=False, label="My ideal campus date is…",
        widget=forms.TextInput(attrs={"placeholder": "Sunset walk and mandazi by the library 🌅"}))
    love_language = _sel(Profile.LOVE, "My love language")

    class Meta:
        model = Profile
        fields = BASICS + [f for f in ABOUT if f != "course"]

    def __init__(self, *args, user=None, only=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user
        self.initial["interests"] = self.instance.interest_list
        self.initial["course"] = user.course if user else ""
        if only:
            for name in list(self.fields):
                if name not in only:
                    del self.fields[name]

    def clean_full_name(self):
        v = " ".join(self.cleaned_data["full_name"].split())
        if len(v) < 2:
            raise forms.ValidationError("Please enter your name.")
        return v

    def clean_interests(self):
        v = self.cleaned_data.get("interests") or []
        if len(v) > Profile.MAX_INTERESTS:
            raise forms.ValidationError(f"Pick up to {Profile.MAX_INTERESTS} interests.")
        return ",".join(v)

    def save(self, commit=True):
        obj = super().save(commit)
        u = self.user
        if u is not None:
            if "course" in self.fields:
                u.course = self.cleaned_data.get("course", "").strip()
            if "full_name" in self.fields:
                parts = obj.full_name.split(" ", 1)
                u.first_name, u.last_name = parts[0], (parts[1] if len(parts) > 1 else "")
            u.save()
        return obj
