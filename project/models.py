# Name: Stanley Lin
# BU Email: stanley0@bu.edu
# Description: This file set the data and data type we need.
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

# Create your models here.

class Match(models.Model):
    opponent_name = models.CharField(max_length=30)
    played_on = models.DateField()
    event_name = models.CharField(max_length=30, blank=True)
    recording = models.FileField(upload_to="match_recording/")

    def __str__(self):
        return f'vs. {self.opponent_name} at {self.played_on}'


class LossTag(models.Model):
    class Cause(models.TextChoices):
        SERVE_ERROR = "serve_error", "Serve error"
        RETURN_ERROR = 'return_error', "Return error"
        BLOCK_ERROR = "block_error", "Block error"
        FOREHAND_LOOP_ERROR = "forehand_loop_error", "Forehand loop error"
        BACKHAND_LOOP_ERROR = "backhand_loop_error", "Backhand loop error"
        PUSH_ERROR = "push_error", "Push error"
        FOOTWORK_ISSUE = "footwork_issue", "Footwork issue"
        OTHER = "other", "Other"

    match = models.ForeignKey(
        Match,
        on_delete=models.CASCADE,
    )

    practice_goal = models.ForeignKey(
        "PracticeGoal",
        on_delete=models.SET_NULL,
        null=True,
        blank=True, 
    )

    timestamp_seconds = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        validators=[MinValueValidator(0)],
    )
    cause = models.CharField(max_length=30, choices=Cause.choices)
    notes = models.TextField(blank=True)

    def __str__(self):
        return f"{self.get_cause_display()} at {self.timestamp_seconds}s"


class PracticeGoal(models.Model):
    class Status(models.TextChoices):
        ACTIVE = "active", "Active"
        COMPLETED = "completed", "Completed"
    class Origin(models.TextChoices):
        GENERATED = "generated", "Generated"
        MANUAL = "manual", "Manual"

    origin = models.CharField(
        max_length=10,
        choices=Origin.choices,
        default=Origin.MANUAL,
    )

    cause = models.CharField(max_length=30, choices=LossTag.Cause.choices, null=True, blank=True,)
    title = models.CharField(max_length=120)
    training_focus = models.TextField()
    created_on = models.DateField(auto_now_add=True)
    status = models.CharField(
        max_length=10,
        choices=Status.choices,
        default=Status.ACTIVE,
    )

    def __str__(self):
        return self.title


class PracticeResult(models.Model):
    goal = models.ForeignKey(
        PracticeGoal,
        on_delete=models.CASCADE,
    )
    practiced_at = models.DateField()
    duration_minutes = models.PositiveIntegerField(
        validators=[MinValueValidator(1)],
    )
    notes = models.TextField(blank=True)

    def __str__(self):
        return f"{self.goal} ({self.duration_minutes} min)"