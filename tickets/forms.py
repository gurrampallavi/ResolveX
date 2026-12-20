from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from .models import Complaint


class RegisterForm(UserCreationForm):
    email = forms.EmailField(required=True)

    class Meta:
        model = User
        fields = ['username', 'email', 'password1', 'password2']


class ComplaintForm(forms.ModelForm):
    class Meta:
        model = Complaint
        fields = ['subject', 'description', 'category', 'priority', 'attachment']

        widgets = {
            'description': forms.Textarea(attrs={'rows': 5}),
        }

from .models import ComplaintFeedback
class FeedbackForm(forms.ModelForm):
    rating = forms.TypedChoiceField(
        choices=[
            (1, '1 - ★ - Very Poor'),
            (2, '2 - ★★ - Poor'),
            (3, '3 - ★★★ - Average'),
            (4, '4 - ★★★★ - Very Good'),
            (5, '5 - ★★★★★ - Excellent'),
        ],
        coerce=int,
        widget=forms.RadioSelect()
    )

    class Meta:
        model = ComplaintFeedback
        fields = ['rating', 'comment']

        widgets = {
            'comment': forms.Textarea(attrs={
                'rows': 4,
                'placeholder': 'Share your feedback...'
            }),
        }

from .models import RefundRequest
class RefundRequestForm(forms.ModelForm):
    request_type = forms.ChoiceField(
        choices=RefundRequest.REQUEST_TYPES,
        widget=forms.RadioSelect(),
        required=True
    )

    class Meta:
        model = RefundRequest
        fields = ['request_type', 'reason']

        widgets = {
            'reason': forms.Textarea(attrs={
                'rows': 4,
                'placeholder': 'Explain your reason...'
            }),
        }
