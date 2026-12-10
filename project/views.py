from django.shortcuts import get_object_or_404, render, redirect
from django.contrib import messages
from django.views.generic import ListView, DetailView, CreateView
from django.db.models import Count
from django.db import transaction
from .models import Match, LossTag, PracticeGoal, PracticeResult
from .forms import LossTagForm, PracticeResultForm, MatchForm
from django.urls import reverse
from django.views.decorators.http import require_POST
# Create your views here.

class MatchListView(ListView):
    model = Match
    template_name = "project/match_list.html"
    context_object_name = "matches"

class MatchDetailView(DetailView):
    model = Match
    template_name = "project/match_detail.html"
    context_object_name = "match"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["form"] = LossTagForm()
        return context

class LossTagCreateView(CreateView):
    model = LossTag
    form_class = LossTagForm
    template_name = "project/match_detail.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["match"] = Match.objects.get(pk=self.kwargs["pk"])
        return context

    def form_valid(self, form):
        match = Match.objects.get(pk=self.kwargs["pk"])
        form.instance.match = match
        return super().form_valid(form)

    def get_success_url(self):
        return reverse("project:match_detail", kwargs={'pk': self.object.match_id})

def get_loss_summary():
    pending_tags = LossTag.objects.exclude(
        practice_goal__status=PracticeGoal.Status.COMPLETED
    )
    rows = list(
        pending_tags.values("cause")
        .annotate(total=Count("pk"))
        .order_by("-total", "cause")
    )

    total_tags = sum(row["total"] for row in rows)
    cause_labels = dict(LossTag.Cause.choices)

    for row in rows:
        row["label"] = cause_labels.get(row["cause"], row["cause"])
        row["percentage"] = round(row["total"] / total_tags * 100, 1)

    return rows, total_tags


def loss_analysis(request):
    rows, total_tags = get_loss_summary()

    return render(
        request,
        "project/analysis.html",
        {"rows": rows, "total_tags": total_tags},
    )

def practice_plan_list(request):
    tag_counts = (
        LossTag.objects.filter(
            practice_goal__status=PracticeGoal.Status.ACTIVE,
            practice_goal__origin=PracticeGoal.Origin.GENERATED,
        )
        .values("practice_goal_id")
        .annotate(total=Count("pk"))
    )

    counts_by_plan = {
        row["practice_goal_id"]: row["total"]
        for row in tag_counts
    }
    total_active_tags = sum(counts_by_plan.values())

    generated_plans = []
    active_plans = PracticeGoal.objects.filter(
        status=PracticeGoal.Status.ACTIVE,
        origin=PracticeGoal.Origin.GENERATED,
    ).order_by("pk")

    for plan in active_plans:
        plan.loss_count = counts_by_plan.get(plan.pk, 0)
        plan.loss_percentage = (
            plan.loss_count / total_active_tags * 100
            if total_active_tags
            else 0.0
        )
        generated_plans.append(plan)

    generated_plans.sort(key=lambda plan: plan.loss_count, reverse=True)

    completed_plans = PracticeGoal.objects.filter(
        status=PracticeGoal.Status.COMPLETED,
        origin=PracticeGoal.Origin.GENERATED,
    )

    return render(
        request,
        "project/practice_plan_list.html",
        {
            "active_plans": generated_plans,
            "completed_plans": completed_plans,
        },
    )

class PracticePlanDetailView(DetailView):
    queryset = PracticeGoal.objects.filter(origin=PracticeGoal.Origin.GENERATED)
    template_name = "project/practice_plan_detail.html"
    context_object_name = "plan"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["practice_results"] = PracticeResult.objects.filter(goal=self.object).order_by("-practiced_at", "-pk")
        return context

class PracticeResultCreateView(CreateView):
    model = PracticeResult
    form_class = PracticeResultForm
    template_name = "project/practice_result_form.html"

    def dispatch(self, request, *args, **kwargs):
        self.plan = get_object_or_404(
            PracticeGoal, pk=kwargs["pk"], origin=PracticeGoal.Origin.GENERATED
        )
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["plan"] = self.plan
        return context
    
    def form_valid(self, form):
        form.instance.goal = self.plan
        return super().form_valid(form)
    
    def get_success_url(self):
        return reverse(
        "project:practice_plan_detail",
        kwargs={"pk": self.object.goal_id},
        )

@require_POST
def complete_practice_plan(request, pk):
    plan = get_object_or_404(PracticeGoal, pk=pk, origin=PracticeGoal.Origin.GENERATED)

    if plan.status == PracticeGoal.Status.COMPLETED:
        return redirect("project:practice_plan_detail", pk=plan.pk)

    if not PracticeResult.objects.filter(goal=plan).exists():
        messages.error(request, "Log a practice session before marking this plan complete.")
        return redirect("project:practice_plan_detail", pk=plan.pk)

    plan.status = PracticeGoal.Status.COMPLETED
    plan.save(update_fields=["status"])
    return redirect("project:practice_plan_detail", pk=plan.pk)

TRAINING_PLANS = {
    LossTag.Cause.SERVE_ERROR: (
        "Improve serve consistency",
        "Practice serving to the same target with consistent contact.",
    ),
    LossTag.Cause.RETURN_ERROR: (
        "Improve serve returns",
        "Practice returning short backspin serves with a controlled push.",
    ),
    LossTag.Cause.BLOCK_ERROR: (
        "Improve block control",
        "Practice blocking topspin with a steady paddle angle.",
    ),
    LossTag.Cause.FOREHAND_LOOP_ERROR: (
        "Improve forehand loop timing",
        "Practice getting into position early and contacting the ball in front.",
    ),
    LossTag.Cause.BACKHAND_LOOP_ERROR: (
        "Improve backhand loop consistency",
        "Practice crosscourt backhand loops against backspin.",
    ),
    LossTag.Cause.PUSH_ERROR: (
        "Improve push control",
        "Practice keeping pushes low and placing them short or deep.",
    ),
    LossTag.Cause.FOOTWORK_ISSUE: (
        "Improve footwork and recovery",
        "Practice moving between the forehand and backhand corners.",
    ),
}

@require_POST
def generate_practice_plans(request):
    with transaction.atomic():
        for cause, (title, training_focus) in TRAINING_PLANS.items():
            if PracticeGoal.objects.filter(
                cause=cause,
                origin=PracticeGoal.Origin.GENERATED,
                status=PracticeGoal.Status.ACTIVE,
            ).exists():
                continue

            unassigned_tags = LossTag.objects.filter(
                cause=cause,
                practice_goal__isnull=True,
            )
            if not unassigned_tags.exists():
                continue

            plan = PracticeGoal.objects.create(
                cause=cause,
                origin=PracticeGoal.Origin.GENERATED,
                title=title,
                training_focus=training_focus,
            )
            unassigned_tags.update(practice_goal=plan)

    return redirect("project:practice_plan_list")

class MatchCreateView(CreateView):
    model = Match
    form_class = MatchForm
    template_name = "project/match_form.html"

    def get_success_url(self):
        return reverse(
            "project:match_detail",
            kwargs={"pk": self.object.pk},
        )