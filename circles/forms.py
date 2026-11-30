from django import forms

from .models import FamilyCircle


class CircleForm(forms.ModelForm):
    class Meta:
        model = FamilyCircle
        fields = ['circle_name']
        labels = {'circle_name': 'Circle name'}
        help_texts = {'circle_name': 'Example: The Sanchez Family'}

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        # The user who owns the circle (used for the duplicate-name rule)
        self.owner = user

    def clean_circle_name(self):
        name = ' '.join(self.cleaned_data['circle_name'].split())  # trim + collapse spaces
        if len(name) < 3:
            raise forms.ValidationError('Circle name must be at least 3 characters.')

        owner = self.owner
        if owner is None and self.instance.pk:
            owner = self.instance.created_by
        if owner is not None:
            duplicates = FamilyCircle.objects.filter(created_by=owner, circle_name__iexact=name)
            if self.instance.pk:
                duplicates = duplicates.exclude(pk=self.instance.pk)
            if duplicates.exists():
                raise forms.ValidationError('You already have a circle with that name.')
        return name


class JoinCircleForm(forms.Form):
    invite_code = forms.CharField(
        max_length=20,
        label='Invite code',
        help_text='Ask your family administrator for the 8-character code.',
    )

    def clean_invite_code(self):
        code = self.cleaned_data['invite_code'].strip().upper()
        if len(code) != 8 or not code.isalnum():
            raise forms.ValidationError('An invite code has exactly 8 letters and numbers.')
        return code
