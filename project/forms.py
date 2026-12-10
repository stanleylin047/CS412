from django import forms
from .models import LossTag, PracticeResult, Match

class LossTagForm(forms.ModelForm):
    class Meta:
        model = LossTag
        fields = ['timestamp_seconds', 'cause', 'notes']

class PracticeResultForm(forms.ModelForm):
    class Meta:
        model = PracticeResult
        fields = ['practiced_at', 'duration_minutes', 'notes']

class MatchForm(forms.ModelForm):
    class Meta:
        model = Match
        fields = ['opponent_name', 'played_on', 'event_name', 'recording']