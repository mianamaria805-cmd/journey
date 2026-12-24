from django import forms
from .models import Grade, Homework, Attendance, Appeal, ScheduleEntry, HomeworkSubmission, Debt
from accounts.models import User
from .models import HomeSection, HomeItem


class GradeForm(forms.ModelForm):
    class Meta:
        model = Grade
        fields = ('student', 'subject', 'value', 'date', 'comment')
        widgets = {'date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'})}

    def __init__(self, *args, teacher=None, **kwargs):
        super().__init__(*args, **kwargs)
        if teacher:
            self.fields['student'].queryset = User.objects.filter(
                role='student', group__in=teacher.teacher_profile.groups.all()
            )
            self.fields['subject'].queryset = teacher.teacher_profile.subjects.all()
        for f in self.fields.values():
            f.widget.attrs.setdefault('class', 'form-control')


class HomeworkForm(forms.ModelForm):
    class Meta:
        model = Homework
        fields = (
            'group', 'subject', 'students', 'title', 'description',
            'submission_type', 'file', 'due_date'
        )
        widgets = {
            'due_date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'students': forms.CheckboxSelectMultiple(),
            'description': forms.Textarea(attrs={'rows': 4, 'class': 'form-control'}),
        }

    def __init__(self, *args, teacher=None, **kwargs):
        super().__init__(*args, **kwargs)
        if teacher:
            groups = teacher.teacher_profile.groups.all()
            self.fields['group'].queryset = groups
            self.fields['subject'].queryset = teacher.teacher_profile.subjects.all()
            self.fields['students'].queryset = User.objects.filter(role='student', group__in=groups)
        for f in self.fields.values():
            f.widget.attrs.setdefault('class', 'form-control')


class HomeworkSubmissionForm(forms.ModelForm):
    class Meta:
        model = HomeworkSubmission
        fields = ('file', 'comment')
        widgets = {
            'comment': forms.Textarea(attrs={
                'rows': 2, 'class': 'form-control',
                'placeholder': 'Комментарий (необязательно)'
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for f in self.fields.values():
            f.widget.attrs.setdefault('class', 'form-control')


class AttendanceForm(forms.ModelForm):
    class Meta:
        model = Attendance
        fields = ('student', 'schedule_entry', 'date', 'status')
        widgets = {'date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'})}


class AppealForm(forms.ModelForm):
    class Meta:
        model = Appeal
        fields = ('message',)
        widgets = {'message': forms.Textarea(attrs={
            'rows': 4, 'class': 'form-control',
            'placeholder': 'Ваше сообщение администратору...'
        })}


class ScheduleEntryForm(forms.ModelForm):
    class Meta:
        model = ScheduleEntry
        fields = ('day', 'start_time', 'end_time', 'group', 'subject', 'teacher', 'room')
        widgets = {
            'start_time': forms.TimeInput(attrs={'type': 'time', 'class': 'form-control'}),
            'end_time': forms.TimeInput(attrs={'type': 'time', 'class': 'form-control'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['teacher'].queryset = User.objects.filter(role='teacher')
        for f in self.fields.values():
            f.widget.attrs.setdefault('class', 'form-control')


class DebtForm(forms.ModelForm):
    class Meta:
        model = Debt
        fields = ('student', 'subject', 'description')
        widgets = {
            'description': forms.Textarea(attrs={'rows': 2, 'class': 'form-control'}),
        }

    def __init__(self, *args, teacher=None, **kwargs):
        super().__init__(*args, **kwargs)
        if teacher:
            groups = teacher.teacher_profile.groups.all()
            self.fields['student'].queryset = User.objects.filter(role='student', group__in=groups)
            self.fields['subject'].queryset = teacher.teacher_profile.subjects.all()
        for f in self.fields.values():
            f.widget.attrs.setdefault('class', 'form-control')





class HomeItemForm(forms.ModelForm):
    class Meta:
        model = HomeItem
        fields = ('section', 'title', 'text', 'file')
        widgets = {
            'text': forms.Textarea(attrs={'rows': 4, 'class': 'form-control'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for f in self.fields.values():
            f.widget.attrs.setdefault('class', 'form-control')