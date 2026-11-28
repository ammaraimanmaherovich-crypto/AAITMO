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
check("Одно занятие 1500 руб", c.calculate_price(1) == 150000)
check("Два занятия со скидкой 10 процентов", c.calculate_price(2) == 270000)
check("Неудачная оплата не создаёт запись", c.book_lesson("Иван", ["A"], False) is None and not s.bookings)
check("После неудачной оплаты окно свободно", s.slots["A"] == "free")
b = c.book_lesson("Иван", ["A", "B"], True)
check("Оплаченный пакет подтверждён", b.status == "confirmed" and b.amount == 270000)
check("Оба оплаченных окна закрыты", s.get_free_slots() == ["C", "D"])
rejects("Повторная запись запрещена", lambda: c.book_lesson("Другой", ["A"], True))
rejects("Пакет с занятым окном отклонён", lambda: c.book_lesson("Другой", ["C", "A"], True))
check("Частичное удержание отменено", s.slots["C"] == "free")
rejects("Дубли окна запрещены", lambda: c.book_lesson("Иван", ["C", "C"], True))
rejects("Пустое имя запрещено", lambda: c.book_lesson("", ["C"], True))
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
print("ИТОГО:", passed, "проверка пройдена")
