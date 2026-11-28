"""Запуск: python3 И/check_work.py из корня репозитория."""
import runpy
from pathlib import Path

root = Path(__file__).resolve().parents[1]
a = runpy.run_path(str(root / "Прототип/guitar_app.py"))
r = runpy.run_path(str(root / "И/rooms_agent.py"))
passed = 0


def check(name, condition):
    global passed
    assert condition, name
    passed += 1
    print("OK:", name)


def rejects(name, function):
    try:
        function()
    except ValueError:
        check(name, True)
    else:
        raise AssertionError(name)


s = a["Schedule"]()
for slot in ["A", "B", "C", "D"]:
    s.add_slot(slot)
c = a["BookingController"](s, a["PaymentService"]())
c.current_user = {"username": "ivan", "role": "student"}
check("Одно занятие 1500 руб", c.calculate_price(1) == 150000)
check("Два занятия со скидкой 10 процентов", c.calculate_price(2) == 270000)
check("Неудачная оплата не создаёт запись", c.book_lesson("ivan", ["A"], False) is None and not s.bookings)
check("После неудачной оплаты окно свободно", s.slots["A"] == "free")
b = c.book_lesson("ivan", ["A", "B"], True)
check("Оплаченный пакет подтверждён", b.status == "confirmed" and b.amount == 270000)
check("Оба оплаченных окна закрыты", s.get_free_slots() == ["C", "D"])
rejects("Повторная запись запрещена", lambda: c.book_lesson("ivan", ["A"], True))
rejects("Пакет с занятым окном отклонён", lambda: c.book_lesson("ivan", ["C", "A"], True))
check("Частичное удержание отменено", s.slots["C"] == "free")
rejects("Дубли окна запрещены", lambda: c.book_lesson("ivan", ["C", "C"], True))
rejects("Пустое имя запрещено", lambda: c.book_lesson("", ["C"], True))
c.current_user = {"username": "teacher", "role": "teacher"}
c.add_note(b, "Повторить аккорды")
check("Заметка ДЗ сохранена", b.notes == ["Повторить аккорды"])
for filename in ["notes.pdf", "notes.jpeg", "notes.jpg"]:
    c.send_material(b, "Ноты", filename)
check("PDF и JPEG приняты", len(b.materials) == 3)
rejects("Другой формат отклонён", lambda: c.send_material(b, "Ноты", "notes.exe"))
r["add_room"]("Гитара")
r["create_booking"]("Гитара", 10, 12)
r["create_booking"]("Гитара", 12, 13)
check("Соседние интервалы разрешены", len(r["bookings"]) == 2)
rejects("Пересечение интервалов отклонено", lambda: r["create_booking"]("Гитара", 11, 13))
rejects("Неверный интервал отклонён", lambda: r["create_booking"]("Гитара", 15, 14))
rejects("Несуществующая комната отклонена", lambda: r["create_booking"]("Нет", 15, 16))
rejects("Дробные часы отклонены", lambda: r["create_booking"]("Гитара", 15.5, 16))
rejects("Повторная комната отклонена", lambda: r["add_room"]("Гитара"))
try:
    quantity = "5"
    result = quantity + 1
except TypeError as error:
    print("Намеренная ошибка:", type(error).__name__, str(error))
    check("Исправление типа данных", int(quantity) + 1 == 6)
import tempfile
with tempfile.TemporaryDirectory() as directory:
    path = Path(directory) / "accounts.local.json"
    auth = a["AuthService"](path)
    rejects("Регистрация до настройки запрещена", lambda: auth.register_student("ivan", "test-12345"))
    auth.setup_teacher("test-teacher-123")
    auth.register_student("ivan", "test-student-123")
    check("Роль учителя закреплена", auth.login("teacher", "test-teacher-123")["role"] == "teacher")
    check("Ученик получает роль student", auth.login("ivan", "test-student-123")["role"] == "student")
    rejects("Неверный пароль отклонён", lambda: auth.login("teacher", "wrong"))
    rejects("Нельзя зарегистрировать педагога", lambda: auth.register_student("teacher", "test-12345"))
    rejects("Нельзя повторить настройку", lambda: auth.setup_teacher("test-other-123"))
    rejects("Короткий пароль запрещён", lambda: auth.register_student("new", "123"))
    check("В файле нет открытого пароля", "test-student-123" not in path.read_text())
    check("Аккаунты читаются после перезапуска", a["AuthService"](path).login("ivan", "test-student-123")["role"] == "student")
    c.current_user = auth.login("ivan", "test-student-123")
    rejects("Ученик не добавляет время", lambda: c.add_slot("E"))
    rejects("Ученик не пишет заметки ДЗ", lambda: c.add_note(b, "Чужое ДЗ"))
    rejects("Ученик не отправляет материалы", lambda: c.send_material(b, "Чужое", "file.pdf"))
    rejects("Ученик не записывает другого", lambda: c.book_lesson("other", ["C"], True))
    check("Ученик видит свои записи", c.get_bookings() == [b])
    c.current_user = {"username": "other", "role": "student"}
    check("Другой ученик не видит чужие записи", c.get_bookings() == [])
    c.current_user = None
    rejects("Без входа записи недоступны", c.get_bookings)
    c.current_user = auth.login("teacher", "test-teacher-123")
    check("Педагог видит расписание", c.get_bookings() == [b])
print("ИТОГО:", passed, "проверок пройдено")
