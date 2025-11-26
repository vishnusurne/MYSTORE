from django import forms
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError

class CheckoutForm(forms.Form):
    shipping_address = forms.CharField(
        widget=forms.Textarea(attrs={'rows':3, 'class':'form-control'})
    )

    payment_method = forms.ChoiceField(
        choices=[
            ('UPI', 'UPI'),
            ('CARD', 'Card'),
            ('COD', 'Cash on Delivery'),
        ],
        widget=forms.Select(attrs={'class':'form-select'})
    )

    upi_id = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={'class':'form-control'})
    )

    card_number = forms.CharField(
        required=False,
        max_length=16,
        widget=forms.TextInput(attrs={'class':'form-control'})
    )

    card_expiry = forms.CharField(
        required=False,
        max_length=5,
        widget=forms.TextInput(attrs={'class':'form-control'})
    )

    card_cvv = forms.CharField(
        required=False,
        max_length=3,
        widget=forms.PasswordInput(attrs={'class':'form-control'})
    )


class UserRegistrationForm(forms.ModelForm):
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={"class": "form-control"}),
        label="Password"
    )
    confirm_password = forms.CharField(
        widget=forms.PasswordInput(attrs={"class": "form-control"}),
        label="Confirm Password"
    )

    class Meta:
        model = User
        fields = ["username", "email", "password"]
        widgets = {
            "username": forms.TextInput(attrs={"class": "form-control"}),
            "email": forms.EmailInput(attrs={"class": "form-control"}),
        }

    def clean(self):
        cleaned_data = super().clean()
        p1 = cleaned_data.get("password")
        p2 = cleaned_data.get("confirm_password")

        if p1 and p2 and p1 != p2:
            raise ValidationError("Passwords do not match")
        return cleaned_data

    # --- THIS IS THE MISSING PART ---
    def save(self, commit=True):
        # 1. Create the user object but do not save to database yet
        user = super().save(commit=False)
        
        # 2. Encrypt (Hash) the password
        user.set_password(self.cleaned_data["password"])
        
        # 3. Save the user to the database
        if commit:
            user.save()
        return user

