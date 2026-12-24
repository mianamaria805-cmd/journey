from django.contrib import admin
from .models import (
    Group, Subject, TeacherProfile, ScheduleEntry,
    Grade, Attendance, Homework, HomeworkSubmission, Debt, Appeal,
    HomeSection, HomeItem,
)

for model in (Group, Subject, TeacherProfile, ScheduleEntry,
              Grade, Attendance, Homework, HomeworkSubmission, Debt, Appeal,
              HomeSection, HomeItem):
    admin.site.register(model)