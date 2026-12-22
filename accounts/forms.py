from django import forms
from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from .models import AdmissionRecord, User, normalize_adm


class AdmissionCheckForm(forms.Form):
    admission_number = forms.CharField(max_length=30, label="Admission number",
        widget=forms.TextInput(attrs={"placeholder": "e.g. CPE/3671/25", "autocomplete": "off"}))
    course = forms.CharField(max_length=120, label="Your course",
        widget=forms.TextInput(attrs={"placeholder": "e.g. Computer Engineering", "list": "courses"}))

    def clean_admission_number(self):
        adm = normalize_adm(self.cleaned_data["admission_number"])
        rec = AdmissionRecord.objects.filter(admission_number=adm).first()
        if not rec:
            raise forms.ValidationError("We couldn't find that admission number. Check it and try again.")
        if rec.registered or User.objects.filter(username=adm).exists():
            raise forms.ValidationError("This admission number already has an account. Please log in.")
        self.record = rec
        return adm


class SetPasswordForm(forms.Form):
    password1 = forms.CharField(label="Password", widget=forms.PasswordInput(attrs={"placeholder": "At least 6 characters"}))
    password2 = forms.CharField(label="Confirm password", widget=forms.PasswordInput(attrs={"placeholder": "Type it again"}))
    terms = forms.BooleanField(label="I confirm that I am 18 or older and I agree to the Community Guidelines",
                               error_messages={"required": "You need to confirm this to join."})

    def clean(self):
        data = super().clean()
        p1, p2 = data.get("password1"), data.get("password2")
        if p1 and p2:
            if p1 != p2:
                self.add_error("password2", "Passwords don't match.")
            else:
                validate_password(p1)
        return data


class LoginForm(forms.Form):
    admission_number = forms.CharField(label="Admission number",
        widget=forms.TextInput(attrs={"placeholder": "e.g. CPE/3671/25", "autocomplete": "username"}))
    password = forms.CharField(widget=forms.PasswordInput(attrs={"placeholder": "Your password", "autocomplete": "current-password"}))

    def clean(self):
        data = super().clean()
        if data.get("admission_number") and data.get("password"):
            adm = normalize_adm(data["admission_number"])
            banned = User.objects.filter(username=adm, is_active=False).first()
            if banned and banned.check_password(data["password"]):
                raise forms.ValidationError("This account has been suspended for breaking the community guidelines.")
            user = authenticate(username=adm, password=data["password"])
            if not user:
                raise forms.ValidationError("Wrong admission number or password.")
            if not user.is_active:
                raise forms.ValidationError("This account has been suspended.")
            self.user = user
        return data
