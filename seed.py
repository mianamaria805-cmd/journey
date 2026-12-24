import os
import django
import random
import sqlite3
import hashlib
from datetime import date, timedelta

DB_NAME = "db.sqlite3"

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'electronic_journal.settings')
django.setup()

from django.contrib.auth.hashers import make_password

def get_hash(password):
    return make_password(password)

def connect():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def seed():
    conn = connect()
    cur = conn.cursor()

    # =========================================================
    # 1. ПОДКЛЮЧЕНИЕ И ПОДГОТОВКА
    # =========================================================
    cur.execute("SELECT COUNT(*) FROM accounts_user")
    if cur.fetchone()[0] > 0:
        print("База уже содержит данные — сидирование пропущено.")
        conn.close()
        return

    # =========================================================
    # 2. INSERT: ГРУППЫ
    # =========================================================
    groups = ['ИС-21', 'ИС-22', 'ПИ-21', 'ПИ-22', 'ЭК-21']
    for g in groups:
        cur.execute("INSERT INTO journal_group (name) VALUES (?)", (g,))
    conn.commit()

    cur.execute("SELECT id, name FROM journal_group")
    group_ids = {row['name']: row['id'] for row in cur.fetchall()}
    print("Группы добавлены:", group_ids)

    # =========================================================
    # 3. INSERT: ПРЕДМЕТЫ
    # =========================================================
    subjects = [
        'Математика', 'Русский язык', 'Литература', 'История',
        'Информатика', 'Программирование', 'Базы данных',
        'Веб-разработка', 'Физика', 'Английский язык',
        'Экономика', 'Философия',
    ]
    for s in subjects:
        cur.execute("INSERT INTO journal_subject (name) VALUES (?)", (s,))
    conn.commit()

    cur.execute("SELECT id, name FROM journal_subject")
    subject_ids = {row['name']: row['id'] for row in cur.fetchall()}
    print("Предметы добавлены:", len(subject_ids))

    # =========================================================
    # 4. INSERT: УЧИТЕЛЯ + ПРОФИЛИ
    # =========================================================
    teachers_data = [
        ('ivanov@journal.ru', 'Иван', 'Иванович', 'Иванов',
         ['Математика', 'Физика'], ['ИС-21', 'ИС-22', 'ПИ-21']),
        ('petrova@journal.ru', 'Мария', 'Сергеевна', 'Петрова',
         ['Русский язык', 'Литература'], ['ИС-21', 'ИС-22', 'ПИ-22']),
        ('sidorov@journal.ru', 'Алексей', 'Петрович', 'Сидоров',
         ['История', 'Философия'], ['ПИ-21', 'ПИ-22', 'ЭК-21']),
        ('kuznetsova@journal.ru', 'Елена', 'Андреевна', 'Кузнецова',
         ['Информатика', 'Программирование'], ['ИС-21', 'ИС-22', 'ПИ-21', 'ПИ-22']),
        ('smirnov@journal.ru', 'Дмитрий', 'Олегович', 'Смирнов',
         ['Базы данных', 'Веб-разработка'], ['ИС-21', 'ПИ-21', 'ПИ-22']),
        ('volkova@journal.ru', 'Ольга', 'Николаевна', 'Волкова',
         ['Английский язык'], ['ИС-21', 'ИС-22', 'ПИ-21', 'ПИ-22', 'ЭК-21']),
        ('morozov@journal.ru', 'Сергей', 'Владимирович', 'Морозов',
         ['Экономика'], ['ЭК-21', 'ПИ-22']),
    ]

    teacher_ids = {}
    for email, first, patr, last, subj_list, group_list in teachers_data:
        cur.execute(
            "INSERT INTO accounts_user "
            "(username, email, password, first_name, last_name, patronymic, role, "
            "is_staff, is_superuser, is_active, must_change_password, date_joined) "
            "VALUES (?, ?, ?, ?, ?, ?, 'teacher', 0, 0, 1, 0, datetime('now'))",
            (email, email, get_hash('teacher123'), first, last, patr)
        )
        user_id = cur.lastrowid
        teacher_ids[email] = user_id

        cur.execute(
            "INSERT INTO journal_teacherprofile (user_id) VALUES (?)",
            (user_id,)
        )
        profile_id = cur.lastrowid

        for s in subj_list:
            cur.execute(
                "INSERT INTO journal_teacherprofile_subjects (teacherprofile_id, subject_id) VALUES (?, ?)",
                (profile_id, subject_ids[s])
            )
        for g in group_list:
            cur.execute(
                "INSERT INTO journal_teacherprofile_groups (teacherprofile_id, group_id) VALUES (?, ?)",
                (profile_id, group_ids[g])
            )
    conn.commit()
    print("Учителя добавлены:", len(teacher_ids))

    # =========================================================
    # 5. INSERT: УЧЕНИКИ (полные ФИО)
    # =========================================================
    students_data = [
        ('student1@journal.ru', 'Александр', 'Дмитриевич', 'Алексеев', 'ИС-21'),
        ('student2@journal.ru', 'Анна', 'Сергеевна', 'Борисова', 'ИС-21'),
        ('student3@journal.ru', 'Максим', 'Игоревич', 'Васильев', 'ИС-21'),
        ('student4@journal.ru', 'Екатерина', 'Павловна', 'Григорьева', 'ИС-21'),
        ('student5@journal.ru', 'Никита', 'Андреевич', 'Дмитриев', 'ИС-22'),
        ('student6@journal.ru', 'Софья', 'Михайловна', 'Егорова', 'ИС-22'),
        ('student7@journal.ru', 'Артём', 'Романович', 'Жуков', 'ИС-22'),
        ('student8@journal.ru', 'Полина', 'Алексеевна', 'Зайцева', 'ПИ-21'),
        ('student9@journal.ru', 'Илья', 'Владимирович', 'Иванов', 'ПИ-21'),
        ('student10@journal.ru', 'Виктория', 'Денисовна', 'Козлова', 'ПИ-21'),
        ('student11@journal.ru', 'Роман', 'Евгеньевич', 'Лебедев', 'ПИ-21'),
        ('student12@journal.ru', 'Дарья', 'Олеговна', 'Макарова', 'ПИ-22'),
        ('student13@journal.ru', 'Кирилл', 'Александрович', 'Никитин', 'ПИ-22'),
        ('student14@journal.ru', 'Алиса', 'Ивановна', 'Орлова', 'ПИ-22'),
        ('student15@journal.ru', 'Тимофей', 'Сергеевич', 'Павлов', 'ЭК-21'),
        ('student16@journal.ru', 'Мария', 'Андреевна', 'Романова', 'ЭК-21'),
        ('student17@journal.ru', 'Егор', 'Павлович', 'Соколов', 'ЭК-21'),
        ('student18@journal.ru', 'Ксения', 'Максимовна', 'Титова', 'ЭК-21'),
    ]

    student_ids = {}
    for email, first, patr, last, group_name in students_data:
        cur.execute(
            "INSERT INTO accounts_user "
            "(username, email, password, first_name, last_name, patronymic, role, group_id, "
            "is_staff, is_superuser, is_active, must_change_password, date_joined) "
            "VALUES (?, ?, ?, ?, ?, ?, 'student', ?, 0, 0, 1, 0, datetime('now'))",
            (email, email, get_hash('student123'), first, last, patr, group_ids[group_name])
        )
        student_ids[email] = cur.lastrowid
    conn.commit()
    print("Ученики добавлены:", len(student_ids))

    # =========================================================
    # 6. INSERT: РАСПИСАНИЕ
    # =========================================================
    schedule_data = [
        (0, '09:00', '10:30', 'ИС-21', 'Математика', 'ivanov@journal.ru', '201'),
        (0, '10:45', '12:15', 'ИС-21', 'Программирование', 'kuznetsova@journal.ru', '305'),
        (0, '12:30', '14:00', 'ИС-21', 'Английский язык', 'volkova@journal.ru', '112'),
        (0, '09:00', '10:30', 'ПИ-21', 'Базы данных', 'smirnov@journal.ru', '302'),
        (0, '10:45', '12:15', 'ПИ-21', 'Математика', 'ivanov@journal.ru', '201'),
        (0, '09:00', '10:30', 'ЭК-21', 'Экономика', 'morozov@journal.ru', '105'),
        (0, '10:45', '12:15', 'ЭК-21', 'История', 'sidorov@journal.ru', '108'),

        (1, '09:00', '10:30', 'ИС-22', 'Русский язык', 'petrova@journal.ru', '110'),
        (1, '10:45', '12:15', 'ИС-22', 'Информатика', 'kuznetsova@journal.ru', '304'),
        (1, '09:00', '10:30', 'ПИ-22', 'Веб-разработка', 'smirnov@journal.ru', '306'),
        (1, '10:45', '12:15', 'ПИ-22', 'Физика', 'ivanov@journal.ru', '203'),
        (1, '12:30', '14:00', 'ПИ-22', 'Литература', 'petrova@journal.ru', '109'),

        (2, '09:00', '10:30', 'ИС-21', 'История', 'sidorov@journal.ru', '108'),
        (2, '10:45', '12:15', 'ИС-21', 'Базы данных', 'smirnov@journal.ru', '302'),
        (2, '09:00', '10:30', 'ПИ-21', 'Программирование', 'kuznetsova@journal.ru', '305'),
        (2, '10:45', '12:15', 'ПИ-21', 'Английский язык', 'volkova@journal.ru', '112'),
        (2, '09:00', '10:30', 'ЭК-21', 'Философия', 'sidorov@journal.ru', '108'),

        (3, '09:00', '10:30', 'ИС-22', 'Математика', 'ivanov@journal.ru', '201'),
        (3, '10:45', '12:15', 'ИС-22', 'Веб-разработка', 'smirnov@journal.ru', '306'),
        (3, '09:00', '10:30', 'ПИ-22', 'Базы данных', 'smirnov@journal.ru', '302'),
        (3, '10:45', '12:15', 'ПИ-22', 'Экономика', 'morozov@journal.ru', '105'),

        (4, '09:00', '10:30', 'ИС-21', 'Физика', 'ivanov@journal.ru', '203'),
        (4, '10:45', '12:15', 'ИС-21', 'Литература', 'petrova@journal.ru', '109'),
        (4, '09:00', '10:30', 'ПИ-21', 'Информатика', 'kuznetsova@journal.ru', '304'),
        (4, '10:45', '12:15', 'ПИ-21', 'История', 'sidorov@journal.ru', '108'),
        (4, '09:00', '10:30', 'ЭК-21', 'Английский язык', 'volkova@journal.ru', '112'),

        (5, '09:00', '10:30', 'ИС-22', 'Программирование', 'kuznetsova@journal.ru', '305'),
        (5, '10:45', '12:15', 'ИС-22', 'История', 'sidorov@journal.ru', '108'),
    ]

    lesson_ids = []
    for day, start, end, group_name, subj_name, teacher_email, room in schedule_data:
        cur.execute(
            "INSERT INTO journal_scheduleentry (day, start_time, end_time, group_id, subject_id, teacher_id, room) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (day, start, end, group_ids[group_name], subject_ids[subj_name], teacher_ids[teacher_email], room)
        )
        lesson_ids.append(cur.lastrowid)
    conn.commit()
    print("Расписание добавлено:", len(lesson_ids))

    # =========================================================
    # 7. INSERT: ОЦЕНКИ
    # =========================================================
    grades_data = [
        ('student1@journal.ru', 'Математика', 'ivanov@journal.ru', 5, 3, 'Отличная работа'),
        ('student1@journal.ru', 'Программирование', 'kuznetsova@journal.ru', 4, 5, 'Хорошо'),
        ('student2@journal.ru', 'Математика', 'ivanov@journal.ru', 4, 2, 'Хорошо'),
        ('student3@journal.ru', 'Математика', 'ivanov@journal.ru', 3, 1, 'Слабо'),
        ('student4@journal.ru', 'Литература', 'petrova@journal.ru', 5, 5, 'Прекрасно'),
        ('student8@journal.ru', 'Базы данных', 'smirnov@journal.ru', 5, 3, 'Отлично'),
        ('student10@journal.ru', 'Программирование', 'kuznetsova@journal.ru', 5, 1, 'Блестяще'),
        ('student15@journal.ru', 'Экономика', 'morozov@journal.ru', 5, 2, 'Отлично'),
    ]
    for email, subj_name, teacher_email, value, days_ago, comment in grades_data:
        cur.execute(
            "INSERT INTO journal_grade (student_id, subject_id, teacher_id, value, date, comment) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (student_ids[email], subject_ids[subj_name], teacher_ids[teacher_email],
             value, (date.today() - timedelta(days=days_ago)).isoformat(), comment)
        )
    conn.commit()
    print("Оценки добавлены:", len(grades_data))

    # =========================================================
    # 8. INSERT: ПОСЕЩАЕМОСТЬ НА МЕСЯЦ
    # =========================================================
    statuses = ['present', 'present', 'present', 'present', 'absent', 'late']
    created_attendance = 0
    for lesson_id in lesson_ids:
        cur.execute("SELECT group_id, day FROM journal_scheduleentry WHERE id = ?", (lesson_id,))
        row = cur.fetchone()
        group_id, lesson_day = row['group_id'], row['day']

        cur.execute("SELECT id FROM accounts_user WHERE role='student' AND group_id = ?", (group_id,))
        students_in_group = [r['id'] for r in cur.fetchall()]

        for days_back in range(0, 30):
            d = date.today() - timedelta(days=days_back)
            if d.weekday() != lesson_day:
                continue
            for st_id in students_in_group:
                status = random.choice(statuses)
                cur.execute(
                    "INSERT OR IGNORE INTO journal_attendance (student_id, schedule_entry_id, date, status) "
                    "VALUES (?, ?, ?, ?)",
                    (st_id, lesson_id, d.isoformat(), status)
                )
                created_attendance += 1
    conn.commit()
    print("Посещаемость добавлена:", created_attendance)

    # =========================================================
    # 9. INSERT: ДОМАШНИЕ ЗАДАНИЯ + СВЯЗЬ M2M
    # =========================================================
    homeworks_data = [
        ('ivanov@journal.ru', 'ИС-21', 'Математика', 'Интегралы: задачи 1–10',
         'Решите задачи из учебника.', 5, 'file'),
        ('kuznetsova@journal.ru', 'ИС-21', 'Программирование', 'Классы и объекты',
         'Реализуйте класс Student.', 7, 'file'),
        ('volkova@journal.ru', 'ИС-21', 'Английский язык', 'Essay',
         'Напишите эссе 150–200 слов.', 10, 'oral'),
        ('smirnov@journal.ru', 'ПИ-21', 'Базы данных', 'Нормализация',
         'Приведите схему БД к 3НФ.', 6, 'file'),
        ('sidorov@journal.ru', 'ПИ-21', 'История', 'Реферат',
         'Подготовьте реферат.', 14, 'oral'),
        ('smirnov@journal.ru', 'ПИ-22', 'Веб-разработка', 'Лендинг',
         'Сверстайте одностраничный сайт.', 12, 'file'),
        ('morozov@journal.ru', 'ЭК-21', 'Экономика', 'Анализ рынка',
         'Проведите анализ рынка.', 9, 'file'),
    ]
    for teacher_email, group_name, subj_name, title, desc, due_days, sub_type in homeworks_data:
        cur.execute(
            "INSERT INTO journal_homework (teacher_id, group_id, subject_id, title, description, due_date, submission_type, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, datetime('now'))",
            (teacher_ids[teacher_email], group_ids[group_name], subject_ids[subj_name],
             title, desc, (date.today() + timedelta(days=due_days)).isoformat(), sub_type)
        )
        hw_id = cur.lastrowid

        cur.execute("SELECT id FROM accounts_user WHERE role='student' AND group_id = ?", (group_ids[group_name],))
        for r in cur.fetchall():
            cur.execute(
                "INSERT INTO journal_homework_students (homework_id, user_id) VALUES (?, ?)",
                (hw_id, r['id'])
            )
    conn.commit()
    print("Домашние задания добавлены:", len(homeworks_data))

    # =========================================================
    # 10. INSERT: ЗАДОЛЖЕННОСТИ
    # =========================================================
    debts_data = [
        ('student3@journal.ru', 'Математика', 'Не сдана контрольная'),
        ('student7@journal.ru', 'Математика', 'Не выполнено ДЗ'),
        ('student14@journal.ru', 'Физика', 'Не сдан практикум'),
    ]
    for email, subj_name, desc in debts_data:
        cur.execute(
            "INSERT INTO journal_debt (student_id, subject_id, description, is_closed, created_at) "
            "VALUES (?, ?, ?, 0, datetime('now'))",
            (student_ids[email], subject_ids[subj_name], desc)
        )
    conn.commit()
    print("Задолженности добавлены:", len(debts_data))

    # =========================================================
    # 11. INSERT: ОБРАЩЕНИЯ
    # =========================================================
    appeals_data = [
        ('student1@journal.ru', 'Не могу найти домашнее задание.', 0, ''),
        ('student5@journal.ru', 'Прошу перенести занятие.', 0, ''),
        ('student8@journal.ru', 'Ошибка в расписании.', 1, 'Спасибо, исправили.'),
    ]
    for email, message, reviewed, comment in appeals_data:
        cur.execute(
            "INSERT INTO journal_appeal (student_id, message, is_reviewed, admin_comment, created_at) "
            "VALUES (?, ?, ?, ?, datetime('now'))",
            (student_ids[email], message, reviewed, comment)
        )
    conn.commit()
    print("Обращения добавлены:", len(appeals_data))

    # =========================================================
    # 12. INSERT: РАЗДЕЛЫ ГЛАВНОЙ + ЗАПИСИ
    # =========================================================
    sections = [
        ('schedule', 'Учебное расписание', 1),
        ('documents', 'Документы', 0),
        ('events', 'Мероприятия', 0),
        ('exams', 'Экзамены', 0),
    ]
    section_ids = {}
    for slug, title, is_sched in sections:
        cur.execute(
            "INSERT INTO journal_homesection (slug, title, is_schedule) VALUES (?, ?, ?)",
            (slug, title, is_sched)
        )
        section_ids[slug] = cur.lastrowid

    cur.execute(
        "INSERT INTO journal_homeitem (section_id, title, text, created_at) VALUES (?, ?, ?, datetime('now'))",
        (section_ids['documents'], 'Устав колледжа', 'Официальный документ.')
    )
    cur.execute(
        "INSERT INTO journal_homeitem (section_id, title, text, created_at) VALUES (?, ?, ?, datetime('now'))",
        (section_ids['events'], 'День открытых дверей', 'Приглашаем 25 мая.')
    )
    cur.execute(
        "INSERT INTO journal_homeitem (section_id, title, text, created_at) VALUES (?, ?, ?, datetime('now'))",
        (section_ids['exams'], 'Расписание экзаменов', 'Экзамены с 10 по 20 июня.')
    )
    conn.commit()
    print("Разделы главной и записи добавлены")

    # =========================================================
    # 13. INSERT: АДМИН
    # =========================================================
    cur.execute(
        "INSERT INTO accounts_user "
        "(username, email, password, first_name, last_name, patronymic, role, "
        "is_staff, is_superuser, is_active, must_change_password, date_joined) "
        "VALUES (?, ?, ?, ?, ?, ?, 'admin', 1, 1, 1, 0, datetime('now'))",
        ('admin@journal.ru', 'admin@journal.ru', get_hash('admin123'),
         'Администратор', 'Системы', 'Иванович')
    )
    conn.commit()
    print("Админ создан: admin@journal.ru / admin123")

    # =========================================================
    # 14. UPDATE: пример изменения данных
    # =========================================================
    cur.execute(
        "UPDATE accounts_user SET patronymic = ? WHERE username = ?",
        ('Александрович', 'student1@journal.ru')
    )
    conn.commit()
    print("UPDATE: отчество student1 изменено")

    # =========================================================
    # 15. SELECT: пример выборки
    # =========================================================
    cur.execute("""
        SELECT u.last_name, u.first_name, g.name AS grp, sub.name AS subj, gr.value
        FROM journal_grade gr
        JOIN accounts_user u ON gr.student_id = u.id
        JOIN journal_subject sub ON gr.subject_id = sub.id
        LEFT JOIN journal_group g ON u.group_id = g.id
        WHERE u.username = ?
        ORDER BY gr.date DESC
    """, ('student1@journal.ru',))
    print("\nSELECT: оценки student1:")
    for row in cur.fetchall():
        print(dict(row))

    # =========================================================
    # 16. DELETE: пример удаления
    # =========================================================
    cur.execute(
        "DELETE FROM journal_appeal WHERE message = ?",
        ('Тестовое обращение для удаления',)
    )
    conn.commit()
    print("\nDELETE: тестовые обращения удалены (если были)")

    conn.close()
    print("\n=== Сидирование SQL завершено ===")


if __name__ == "__main__":
    seed()