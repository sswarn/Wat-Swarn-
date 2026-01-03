from django import forms
from django.contrib.auth import authenticate
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError

from .models import Bid, Project, UserRole


class RoleLoginForm(forms.Form):
    user_id = forms.CharField(label="User ID", max_length=150, widget=forms.TextInput(attrs={"autocomplete": "username"}))
    password = forms.CharField(label="Password", widget=forms.PasswordInput(attrs={"autocomplete": "current-password"}))

    def __init__(self, *args, required_role=None, require_staff=False, **kwargs):
        super().__init__(*args, **kwargs)
        self.required_role = required_role
        self.require_staff = require_staff
        self._user = None

    def clean(self):
        cleaned = super().clean()
        user_id = cleaned.get("user_id")
        password = cleaned.get("password")
        if not user_id or not password:
            return cleaned

        user = authenticate(username=user_id, password=password)
        if user is None:
            raise forms.ValidationError("Invalid ID or password. Please try again.")

        if self.require_staff:
            if not (user.is_staff or user.is_superuser):
                raise forms.ValidationError("You do not have access to the admin panel.")
        else:
            # Council/Contractor must have role
            role = getattr(getattr(user, "user_role", None), "role", None)
            if role is None:
                raise forms.ValidationError("This account has no role assigned. Contact an administrator.")
            if self.required_role and role != self.required_role:
                raise forms.ValidationError("You are not authorized for this portal.")

        self._user = user
        return cleaned

    @property
    def user(self):
        return self._user


class ProjectForm(forms.ModelForm):
    class Meta:
        model = Project
        fields = ["title", "description"]
        widgets = {
            "title": forms.TextInput(attrs={"class": "form-control", "placeholder": "Project title"}),
            "description": forms.Textarea(attrs={"class": "form-control", "rows": 4, "placeholder": "Describe the project..."}),
        }


class BidForm(forms.ModelForm):
    class Meta:
        model = Bid
        fields = ["amount"]
        widgets = {
            "amount": forms.NumberInput(attrs={"class": "form-control", "step": "0.01", "min": "0"}),
        }

# ---------------------------
# Admin Panel Forms (custom CRUD)
# ---------------------------

class AdminProjectForm(forms.ModelForm):
    """Admin Panel form to create/update Projects.

    Admins can create projects on behalf of any Council user.
    """

    class Meta:
        model = Project
        fields = ["title", "description", "created_by", "status"]
        widgets = {
            "title": forms.TextInput(attrs={"class": "form-control", "placeholder": "Project title"}),
            "description": forms.Textarea(
                attrs={"class": "form-control", "rows": 4, "placeholder": "Describe the project..."}
            ),
            "created_by": forms.Select(attrs={"class": "form-select"}),
            "status": forms.Select(attrs={"class": "form-select"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Only Council users can own projects (enforced again at model.clean()).
        self.fields["created_by"].queryset = (
            User.objects.filter(user_role__role=UserRole.Role.COUNCIL).order_by("username")
        )


class AdminBidForm(forms.ModelForm):
    """Admin Panel form to create/update Bids.

    Admins can create bids on behalf of any Contractor user.
    """

    class Meta:
        model = Bid
        fields = ["project", "contractor", "amount", "status"]
        widgets = {
            "project": forms.Select(attrs={"class": "form-select"}),
            "contractor": forms.Select(attrs={"class": "form-select"}),
            "amount": forms.NumberInput(attrs={"class": "form-control", "step": "0.01", "min": "0"}),
            "status": forms.Select(attrs={"class": "form-select"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Only show projects that are not rejected (bidding on rejected projects is forbidden).
        self.fields["project"].queryset = Project.objects.exclude(status=Project.Status.REJECTED).order_by("-created_at")
        # Only Contractor users can place bids (enforced again at model.clean()).
        self.fields["contractor"].queryset = (
            User.objects.filter(user_role__role=UserRole.Role.CONTRACTOR).order_by("username")
        )


class AdminUserBaseForm(forms.ModelForm):
    """Shared fields for creating/updating users via the custom Admin Panel."""

    role = forms.ChoiceField(
        label="Role",
        required=False,
        choices=[("", "— No role —"), *UserRole.Role.choices],
        widget=forms.Select(attrs={"class": "form-select"}),
        help_text="Council/Contractor users need a role to access their portals.",
    )

    class Meta:
        model = User
        fields = ["username", "email", "first_name", "last_name", "is_active", "is_staff", "is_superuser"]
        widgets = {
            "username": forms.TextInput(attrs={"class": "form-control", "placeholder": "e.g. council001"}),
            "email": forms.EmailInput(attrs={"class": "form-control"}),
            "first_name": forms.TextInput(attrs={"class": "form-control"}),
            "last_name": forms.TextInput(attrs={"class": "form-control"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Pre-fill role for edit forms.
        if self.instance and getattr(self.instance, "pk", None):
            self.fields["role"].initial = getattr(getattr(self.instance, "user_role", None), "role", "")

        # Bootstrap checkbox styling for boolean flags.
        for fname in ["is_active", "is_staff", "is_superuser"]:
            if fname in self.fields:
                self.fields[fname].widget.attrs.update({"class": "form-check-input"})

    def clean(self):
        cleaned = super().clean()

        # Enforce: non-staff users should have a Council/Contractor role for portal access.
        role = cleaned.get("role") or ""
        is_staff = bool(cleaned.get("is_staff"))
        is_superuser = bool(cleaned.get("is_superuser"))

        if not (is_staff or is_superuser) and not role:
            raise forms.ValidationError("Non-admin users must have a role (Council or Contractor).")

        if is_superuser and not is_staff:
            cleaned["is_staff"] = True  # Django convention: superusers are staff too.

        return cleaned

    def _save_role(self, user: User):
        role_value = self.cleaned_data.get("role") or ""
        if role_value:
            UserRole.objects.update_or_create(user=user, defaults={"role": role_value})
        else:
            # No role selected: remove role record if it exists.
            UserRole.objects.filter(user=user).delete()


class AdminUserCreateForm(AdminUserBaseForm):
    password1 = forms.CharField(
        label="Password",
        widget=forms.PasswordInput(attrs={"class": "form-control", "autocomplete": "new-password"}),
    )
    password2 = forms.CharField(
        label="Confirm password",
        widget=forms.PasswordInput(attrs={"class": "form-control", "autocomplete": "new-password"}),
    )

    class Meta(AdminUserBaseForm.Meta):
        fields = AdminUserBaseForm.Meta.fields  # username, email, names, active/staff/superuser

    def clean(self):
        cleaned = super().clean()
        pw1 = cleaned.get("password1")
        pw2 = cleaned.get("password2")
        if pw1 and pw2 and pw1 != pw2:
            raise forms.ValidationError("Passwords do not match.")
        if pw1:
            try:
                validate_password(pw1, user=None)
            except ValidationError as e:
                raise forms.ValidationError(list(e.messages))
        return cleaned

    def save(self, commit=True):
        user: User = super().save(commit=False)
        user.set_password(self.cleaned_data["password1"])
        # Ensure Django conventions.
        if user.is_superuser:
            user.is_staff = True
        if commit:
            user.save()
            self._save_role(user)
        return user


class AdminUserUpdateForm(AdminUserBaseForm):
    new_password1 = forms.CharField(
        label="New password",
        required=False,
        widget=forms.PasswordInput(attrs={"class": "form-control", "autocomplete": "new-password"}),
    )
    new_password2 = forms.CharField(
        label="Confirm new password",
        required=False,
        widget=forms.PasswordInput(attrs={"class": "form-control", "autocomplete": "new-password"}),
    )

    class Meta(AdminUserBaseForm.Meta):
        fields = AdminUserBaseForm.Meta.fields

    def clean(self):
        cleaned = super().clean()
        pw1 = cleaned.get("new_password1") or ""
        pw2 = cleaned.get("new_password2") or ""
        if pw1 or pw2:
            if pw1 != pw2:
                raise forms.ValidationError("New passwords do not match.")
            try:
                validate_password(pw1, user=self.instance)
            except ValidationError as e:
                raise forms.ValidationError(list(e.messages))
        return cleaned

    def save(self, commit=True):
        user: User = super().save(commit=False)
        # Ensure Django conventions.
        if user.is_superuser:
            user.is_staff = True

        pw1 = self.cleaned_data.get("new_password1") or ""
        if pw1:
            user.set_password(pw1)

        if commit:
            user.save()
            self._save_role(user)
        return user
