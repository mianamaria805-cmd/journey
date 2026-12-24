from django.urls import path
from . import views

app_name = 'journal'

urlpatterns = [
    path('dashboard/', views.redirect_dashboard, name='redirect_dashboard'),

    # ученик
    path('student/', views.student_dashboard, name='student_dashboard'),
    path('student/journal/', views.student_journal, name='student_journal'),
    path('student/debts/', views.student_debts, name='student_debts'),
    path('student/homeworks/', views.student_homeworks, name='student_homeworks'),
    path('student/homework/<int:homework_id>/submit/', views.submit_homework, name='submit_homework'),
    path('student/teachers/', views.student_teachers_subjects, name='student_teachers_subjects'),
    path('student/appeal/', views.create_appeal, name='create_appeal'),

    # учитель
    path('teacher/', views.teacher_dashboard, name='teacher_dashboard'),
    path('teacher/journal/', views.teacher_journal_select, name='teacher_journal_select'),
    path('teacher/journal/<int:entry_id>/', views.teacher_journal, name='teacher_journal'),
    path('teacher/grade/add/', views.teacher_add_grade, name='teacher_add_grade'),
    path('teacher/homework/create/', views.teacher_create_homework, name='teacher_create_homework'),
    path('teacher/homeworks/', views.teacher_homeworks, name='teacher_homeworks'),
    path('teacher/homework/<int:homework_id>/submissions/', views.teacher_homework_submissions, name='teacher_homework_submissions'),
    path('teacher/debts/', views.teacher_debts, name='teacher_debts'),
    path('teacher/debts/<int:debt_id>/close/', views.teacher_close_debt, name='teacher_close_debt'),
    path('teacher/debts/<int:debt_id>/delete/', views.teacher_delete_debt, name='teacher_delete_debt'),

    # админ
    path('admin-panel/', views.admin_dashboard, name='admin_dashboard'),
    path('admin-panel/schedule/', views.admin_create_schedule, name='admin_create_schedule'),
    path('admin-panel/expel/<int:student_id>/', views.admin_expel_student, name='admin_expel_student'),
    path('admin-panel/attendance/', views.admin_attendance, name='admin_attendance'),
    path('admin-panel/credentials/', views.admin_credentials, name='admin_credentials'),
    path('admin-panel/messages/', views.admin_messages, name='admin_messages'),
    path('admin-panel/home-content/', views.admin_home_content, name='admin_home_content'),
    path('admin-panel/home-content/<int:item_id>/delete/', views.admin_home_item_delete, name='admin_home_item_delete'),
    path('admin-panel/documents/', views.admin_documents, name='admin_documents'),
    path('admin-panel/documents/<int:student_id>/<str:doc_type>/', views.admin_document_view, name='admin_document_view'),
    path('admin-panel/home-content/<int:item_id>/edit/', views.admin_home_item_edit, name='admin_home_item_edit'),
]

